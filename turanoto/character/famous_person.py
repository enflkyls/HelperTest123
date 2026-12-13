import json
import logging
import re
import urllib.parse
import urllib.request
import unicodedata
from typing import Any, Dict

from ..config import FamousPersonConfig


class ResearchUnavailable(RuntimeError):
    pass


def _normalized_name(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def _json_get(url: str, timeout: float, user_agent: str) -> Dict[str, Any]:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": user_agent, "Accept": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = json.loads(response.read().decode("utf-8"))
    if not isinstance(data, dict):
        raise ResearchUnavailable("Search provider returned an invalid response")
    return data


def research_person(
    name: str,
    config: FamousPersonConfig,
    logger: logging.Logger,
) -> Dict[str, Any]:
    if not config.instagram_business_account_id or not config.instagram_access_token:
        return {"status": "unavailable"}
    if not config.instagram_api_version or not re.fullmatch(r"v[0-9]+\.[0-9]+", config.instagram_api_version):
        return {"status": "unavailable"}

    try:
        search_url = "https://www.wikidata.org/w/api.php?" + urllib.parse.urlencode({
            "action": "wbsearchentities",
            "search": name,
            "language": "en",
            "uselang": "en",
            "format": "json",
            "limit": 50,
        })
        search = _json_get(search_url, config.request_timeout_seconds, "TuranOtoYardim/2.0")
        results = search.get("search", [])
        if not isinstance(results, list):
            raise ResearchUnavailable("Wikidata returned invalid search results")
        exact = [
            item for item in results
            if isinstance(item, dict)
            and _normalized_name(str(item.get("label", ""))) == _normalized_name(name)
            and isinstance(item.get("id"), str)
            and re.fullmatch(r"Q[0-9]+", item["id"])
        ]
        if len(exact) != 1:
            return {"status": "ambiguous" if exact else "not_found"}

        entity_id = exact[0]["id"]
        entity_url = "https://www.wikidata.org/w/api.php?" + urllib.parse.urlencode({
            "action": "wbgetentities",
            "ids": entity_id,
            "props": "claims",
            "format": "json",
        })
        entity_data = _json_get(entity_url, config.request_timeout_seconds, "TuranOtoYardim/2.0")
        entity = entity_data.get("entities", {}).get(entity_id, {})
        claims = entity.get("claims", {})
        is_human = any(
            claim.get("mainsnak", {}).get("datavalue", {}).get("value", {}).get("id") == "Q5"
            for claim in claims.get("P31", [])
            if isinstance(claim, dict)
        )
        if not is_human:
            return {"status": "not_person"}

        usernames = {
            claim.get("mainsnak", {}).get("datavalue", {}).get("value")
            for claim in claims.get("P2003", [])
            if isinstance(claim, dict)
            and isinstance(claim.get("mainsnak", {}).get("datavalue", {}).get("value"), str)
        }
        if len(usernames) != 1:
            return {"status": "unavailable"}
        username = usernames.pop()
        if not re.fullmatch(r"[A-Za-z0-9._]{1,30}", username):
            return {"status": "unavailable"}

        version = config.instagram_api_version
        fields = f"business_discovery.username({username}){{username,followers_count}}"
        api_url = (
            f"https://graph.facebook.com/{version}/{config.instagram_business_account_id}?"
            + urllib.parse.urlencode({
                "fields": fields,
                "access_token": config.instagram_access_token,
            })
        )
        profile_data = _json_get(api_url, config.request_timeout_seconds, "TuranOtoYardim/2.0")
        profile = profile_data.get("business_discovery")
        followers = profile.get("followers_count") if isinstance(profile, dict) else None
        returned_username = profile.get("username") if isinstance(profile, dict) else None
        if (
            isinstance(followers, bool)
            or not isinstance(followers, int)
            or not isinstance(returned_username, str)
            or returned_username.casefold() != username.casefold()
        ):
            return {"status": "unavailable"}
        return {
            "status": "verified",
            "account": returned_username,
            "followers": followers,
        }
    except (OSError, ValueError, KeyError, TypeError, ResearchUnavailable) as exc:
        logger.warning("Famous-person research unavailable (%s).", type(exc).__name__)
        return {"status": "unavailable"}
