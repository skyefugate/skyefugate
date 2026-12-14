"""Collect only explicitly public contribution events and repository inventory."""

import json
import subprocess
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import board

USER = "skyefugate"
SCOPE = "public-v2"
PAGE = "pageInfo { hasNextPage endCursor }"
REPO = "nameWithOwner visibility"


def gql(query, **variables):
    try:
        proc = subprocess.run(
            ["gh", "api", "graphql", "--input", "-"],
            input=json.dumps({"query": query, "variables": variables}),
            text=True,
            capture_output=True,
            check=True,
            timeout=60,
        )
        result = json.loads(proc.stdout)
        if result.get("errors") or not result.get("data"):
            raise ValueError("Incomplete response")
        return result["data"]
    except (OSError, subprocess.SubprocessError, ValueError):
        raise RuntimeError("GitHub request failed; refusing refresh") from None


def pages(request):
    cursor, seen = None, set()
    while True:
        page = request(cursor)
        yield from (n for n in page["nodes"] if n is not None)
        if not page["pageInfo"]["hasNextPage"]:
            return
        cursor = page["pageInfo"]["endCursor"]
        if not cursor or cursor in seen:
            raise RuntimeError("Invalid pagination cursor")
        seen.add(cursor)


def public(repo):
    return bool(repo and repo.get("visibility") == "PUBLIC")


def bounds(start, end):
    last = min(
        datetime.combine(end, datetime.max.time(), tzinfo=timezone.utc),
        datetime.now(timezone.utc),
    )
    return dict(
        login=USER,
        start=start.isoformat() + "T00:00:00Z",
        end=last.replace(microsecond=0).isoformat(),
    )


def commit_events(start, end):
    q = (
        "query($login:String!,$start:DateTime!,$end:DateTime!){"
        "user(login:$login){contributionsCollection(from:$start,to:$end){"
        "commitContributionsByRepository(maxRepositories:100){repository{"
        + REPO
        + "} contributions(first:100){nodes{occurredAt commitCount isRestricted} "
        + PAGE
        + "}}}}}"
    )
    groups = gql(q, **bounds(start, end))["user"]["contributionsCollection"][
        "commitContributionsByRepository"
    ]
    if len(groups) >= 100 or any(
        g["contributions"]["pageInfo"]["hasNextPage"]
        for g in groups
        if public(g["repository"])
    ):
        if start == end:
            raise RuntimeError("Commit collection limit reached")
        mid = start + (end - start) // 2
        yield from commit_events(start, mid)
        yield from commit_events(mid + timedelta(days=1), end)
        return
    for g in groups:
        repo = g["repository"]
        if public(repo):
            for n in g["contributions"]["nodes"]:
                if n and not n["isRestricted"]:
                    yield (
                        "commits",
                        repo["nameWithOwner"],
                        n["occurredAt"][:10],
                        n["commitCount"],
                        {},
                    )


def events(start, end):
    yield from commit_events(start, end)
    fields = {
        "prs": (
            "pullRequestContributions",
            "pullRequest{repository{" + REPO + "} createdAt mergedAt}",
        ),
        "issues": ("issueContributions", "issue{repository{" + REPO + "} closed}"),
        "reviews": (
            "pullRequestReviewContributions",
            "pullRequest{repository{" + REPO + "} mergedAt author{login}}",
        ),
        "created": ("repositoryContributions", "repository{" + REPO + "}"),
    }
    for kind, (field, selection) in fields.items():
        q = (
            "query($login:String!,$start:DateTime!,$end:DateTime!,$cursor:String){"
            "user(login:$login){contributionsCollection(from:$start,to:$end){"
            + field
            + "(first:100,after:$cursor){nodes{occurredAt isRestricted "
            + selection
            + "} "
            + PAGE
            + "}}}}"
        )

        def request(cursor):
            return gql(q, **bounds(start, end), cursor=cursor)["user"][
                "contributionsCollection"
            ][field]

        for n in pages(request):
            if n["isRestricted"]:
                continue
            item = n.get("pullRequest") or n.get("issue") or n
            repo = item.get("repository")
            if public(repo):
                yield kind, repo["nameWithOwner"], n["occurredAt"][:10], 1, item


def repos():
    q = (
        "query($login:String!,$cursor:String){user(login:$login){"
        "repositories(ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC,first:100,after:$cursor){"
        "nodes{id nameWithOwner visibility createdAt stargazerCount defaultBranchRef{name}} "
        + PAGE
        + "}}}"
    )
    for r in pages(
        lambda cursor: gql(q, login=USER, cursor=cursor)["user"]["repositories"]
    ):
        if public(r):
            yield r


def languages(repo):
    q = (
        "query($id:ID!,$cursor:String){node(id:$id){... on Repository{visibility "
        "languages(first:100,after:$cursor){edges{size node{name}} " + PAGE + "}}}}"
    )

    def request(cursor):
        node = gql(q, id=repo["id"], cursor=cursor)["node"]
        if not public(node):
            raise RuntimeError("Repository visibility changed")
        conn = node["languages"]
        return {"nodes": conn["edges"], "pageInfo": conn["pageInfo"]}

    return {e["node"]["name"]: e["size"] for e in pages(request)}


def history(repo, user_id, since):
    if not repo["defaultBranchRef"]:
        return
    q = (
        "query($id:ID!,$author:ID!,$since:GitTimestamp!,$cursor:String){"
        "node(id:$id){... on Repository{visibility defaultBranchRef{target{... on Commit{"
        "history(first:100,after:$cursor,since:$since,author:{id:$author}){"
        "nodes{authoredDate additions deletions author{user{login}}} "
        + PAGE
        + "}}}}}}}"
    )

    def request(cursor):
        node = gql(
            q,
            id=repo["id"],
            author=user_id,
            since=since.isoformat() + "T00:00:00Z",
            cursor=cursor,
        )["node"]
        if not public(node):
            raise RuntimeError("Repository visibility changed")
        return node["defaultBranchRef"]["target"]["history"]

    yield from pages(request)


def fetch(today):
    start = today - timedelta(days=364)
    user = gql(
        "query($login:String!){user(login:$login){id createdAt followers{totalCount}}}",
        login=USER,
    )["user"]
    daily, counts, by_repo, recent = Counter(), Counter(), Counter(), Counter()
    commit_repos, merge_times = set(), []
    merged = closed = karma = 0
    for kind, repo, day, n, item in events(start, today):
        if not start.isoformat() <= day <= today.isoformat():
            continue
        daily[day] += n
        counts[kind] += n
        by_repo[repo] += n
        if kind == "commits":
            commit_repos.add(repo)
            if day >= (today - timedelta(days=89)).isoformat():
                recent[repo] += n
        elif kind == "prs" and item.get("mergedAt"):
            merged += 1
            merge_times.append(
                (
                    datetime.fromisoformat(item["mergedAt"])
                    - datetime.fromisoformat(item["createdAt"])
                ).total_seconds()
                / 60
            )
        elif kind == "issues" and item.get("closed"):
            closed += 1
        elif (
            kind == "reviews"
            and item.get("mergedAt")
            and (item.get("author") or {}).get("login") != USER
        ):
            karma += 1
    dates = [start + timedelta(days=i) for i in range(365)]
    dated = [(d.isoformat(), daily[d.isoformat()]) for d in dates]
    days = [n for _, n in dated]
    weekmap = defaultdict(int)
    for d, (_, n) in zip(dates, dated):
        weekmap[d - timedelta(days=(d.weekday() + 1) % 7)] += n
    owned = list(repos())
    langs, repo_langs, hours, commit_days = Counter(), [], [], defaultdict(list)
    added = removed = n_commits = 0
    for repo in owned:
        lang = languages(repo)
        langs.update(lang)
        repo_langs.append((repo["createdAt"][:10], list(lang)))
        for c in history(repo, user["id"], today - timedelta(days=730)):
            if ((c.get("author") or {}).get("user") or {}).get("login") != USER:
                continue
            at = datetime.fromisoformat(c["authoredDate"])
            commit_days[repo["nameWithOwner"].split("/", 1)[1]].append(
                at.date().isoformat()
            )
            if start <= at.date() <= today:
                hours.append(at.astimezone(ZoneInfo("America/Chicago")).hour)
                added += c["additions"]
                removed += c["deletions"]
                n_commits += 1
    top = langs.most_common(6)
    if len(langs) > 6:
        top = top[:5] + [("Other", sum(langs.values()) - sum(n for _, n in top[:5]))]
    denom = sum(langs.values()) or 1
    external = {
        r: n for r, n in by_repo.items() if not r.lower().startswith(USER.lower() + "/")
    }
    busiest = recent.most_common(1)
    joined = datetime.fromisoformat(user["createdAt"]).date()
    return dict(
        today=today.isoformat(),
        total=sum(days),
        commits=counts["commits"],
        prs=counts["prs"],
        reviews=counts["reviews"],
        issues=counts["issues"],
        repos_touched=len(commit_repos),
        followers=user["followers"]["totalCount"],
        stars=sum(r["stargazerCount"] for r in owned),
        repos=len(owned),
        lang_count=len(langs),
        streak=board.streak(days),
        longest=board.longest_streak(days),
        active=board.active_days(days),
        best=board.best_day(dated),
        weekdays=board.weekday_split(
            [((d.weekday() + 1) % 7, n) for d, (_, n) in zip(dates, dated)]
        ),
        chrono=board.chronotype(hours),
        lines=(added, removed) if n_commits else None,
        avg_commit=(added + removed) / n_commits if n_commits else None,
        since=joined.year,
        years=(today - joined).days // 365,
        weeks=list(weekmap.values()),
        busiest=(busiest[0][0].split("/", 1)[1], busiest[0][1]) if busiest else None,
        langs=[(k, v / denom * 100) for k, v in top],
        merged=(merged, counts["prs"]),
        merge_mins=board.median(merge_times),
        issues_closed=(closed, counts["issues"]),
        review_karma=karma,
        field_trips=(sum(external.values()), len(external)),
        team_player=None,
        longest_break=board.longest_break(days),
        comeback=board.comeback(list(weekmap.values())),
        peak_month=board.peak_month(dated),
        necro=board.necromancer(commit_days, today.isoformat()),
        side_quest=board.new_languages(repo_langs, start.isoformat()),
    )
