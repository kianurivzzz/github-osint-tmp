import time

import requests
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_fixed

API_URL = "https://api.github.com"


def _log_retry(retry_state):
    print(f"Повтор запроса, попытка {retry_state.attempt_number}: {retry_state.args}")


@retry(
    retry=retry_if_exception_type(requests.ConnectionError),
    stop=stop_after_attempt(3),
    wait=wait_fixed(2),
    before_sleep=_log_retry,
    reraise=True,
)
def _get(path, token, proxy=None, params=None):
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    proxies = {"http": proxy, "https": proxy} if proxy else None
    response = requests.get(
        f"{API_URL}{path}",
        headers=headers,
        params=params,
        proxies=proxies,
        timeout=10,
    )
    response.raise_for_status()
    return response.json()


def get_profile(login, token, proxy=None):
    data = _get(f"/users/{login}", token, proxy)
    return {
        "login": data["login"],
        "name": data.get("name"),
        "company": data.get("company"),
        "location": data.get("location"),
        "blog": data.get("blog"),
        "created_at": data["created_at"],
    }


def get_repos(login, token, proxy=None):
    data = _get(f"/users/{login}/repos", token, proxy, params={"per_page": 100, "sort": "updated"})
    return [repo["name"] for repo in data if not repo["fork"]]


def get_commit_emails(login, repos, token, proxy=None):
    emails = set()
    for repo in repos:
        try:
            commits = _get(f"/repos/{login}/{repo}/commits", token, proxy, params={"author": login, "per_page": 30})
        except requests.HTTPError:
            continue
        for commit in commits:
            email = commit["commit"]["author"]["email"]
            if not email.endswith("@users.noreply.github.com"):
                emails.add(email)
    return sorted(emails)
