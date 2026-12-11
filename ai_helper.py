"""Gemini API helpers for research support; calculations remain in engine.py."""

import json
import math
import os
import re
import time
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types
import httpx


MODEL_FALLBACKS = [
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
]
RETRY_DELAY_SECONDS = 1
REQUEST_TIMEOUT_MS = 30_000

load_dotenv(dotenv_path=Path(__file__).resolve().with_name(".env"))


def extract_json(text: str) -> dict[str, Any]:
    """Extract the first JSON object from model output, including fenced output."""
    without_fences = re.sub(r"```(?:json)?", "", text, flags=re.IGNORECASE)
    decoder = json.JSONDecoder()
    for start, character in enumerate(without_fences):
        if character != "{":
            continue
        try:
            parsed, _ = decoder.raw_decode(without_fences[start:])
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            return parsed
    raise ValueError("No valid JSON object found in the response.")


def generate_text(
    prompt: str,
    *,
    structured_output: bool = False,
    schema: dict[str, Any] | None = None,
) -> dict[str, str]:
    """Generate text with Gemini, retrying transient failures across models."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return {
            "error": (
                "AI temporarily unavailable: GEMINI_API_KEY is missing from .env. "
                "Try again shortly."
            )
        }
    try:
        client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=REQUEST_TIMEOUT_MS),
        )
        last_error: Exception | None = None
        try:
            for model in MODEL_FALLBACKS:
                for attempt in range(2):
                    try:
                        request = {
                            "model": model,
                            "input": prompt,
                            "store": False,
                        }
                        if structured_output:
                            request["response_format"] = {
                                "type": "text",
                                "mime_type": "application/json",
                                "schema": schema,
                            }
                        response = client.interactions.create(**request)
                        content = response.output_text
                        if not isinstance(content, str) or not content:
                            raise ValueError("Gemini returned an empty response.")
                        return {"text": content, "model_used": model}
                    except Exception as error:
                        last_error = error
                        if not _is_transient_error(error):
                            return {"error": _unavailable_message(error, api_key)}
                        if attempt == 0:
                            time.sleep(RETRY_DELAY_SECONDS)
            return {
                "error": _unavailable_message(
                    last_error or RuntimeError("All configured models failed."),
                    api_key,
                )
            }
        finally:
            client.close()
    except Exception as error:
        return {"error": _unavailable_message(error, api_key)}


def _is_transient_error(error: Exception) -> bool:
    if isinstance(error, (httpx.TimeoutException, TimeoutError)):
        return True
    status_code = getattr(error, "code", None)
    if status_code in (429, 503, 504):
        return True
    message = str(error).lower()
    return any(
        phrase in message
        for phrase in ("overloaded", "high demand", "service_unavailable", "timeout")
    )


def _unavailable_message(error: Exception, api_key: str) -> str:
    reason = str(error).replace(api_key, "[redacted]").strip()
    if not reason:
        reason = error.__class__.__name__
    reason = " ".join(reason.split())[:180]
    return f"AI temporarily unavailable: {reason}. Try again shortly."


def _request_json(
    prompt: str, user_prompt: str, schema: dict[str, Any]
) -> dict[str, Any]:
    """Request JSON from Gemini and extract it from the returned text."""
    generation = generate_text(
        f"{prompt.rstrip()}\n\nInput:\n{user_prompt}\n\nRespond with valid JSON only.",
        structured_output=True,
        schema=schema,
    )
    if "error" in generation:
        return generation
    content = generation["text"]
    try:
        result = extract_json(content)
        result["model_used"] = generation["model_used"]
        return result
    except (json.JSONDecodeError, ValueError) as error:
        return {
            "error": (
                f"Gemini returned invalid JSON: {error}. "
                f"Raw response: {content[:300]}"
            ),
            "model_used": generation["model_used"],
        }


def _validate_text_fields(
    result: dict[str, Any], fields: tuple[str, ...]
) -> str | None:
    for field in fields:
        if not isinstance(result.get(field), str) or not result[field].strip():
            return f"Gemini response is missing a valid '{field}' field."
    return None


GEOGRAPHY_ALIASES = (
    ("United States of America", "USA"),
    ("United Arab Emirates", "UAE"),
    ("United Kingdom", "UK"),
    ("Kingdom of Saudi Arabia", "Saudi Arabia"),
    ("Saudi Arabia", "Saudi Arabia"),
    ("United States", "USA"),
    ("North America", "North America"),
    ("South Africa", "South Africa"),
    ("New Zealand", "New Zealand"),
    ("U.S.A.", "USA"),
    ("U.S.", "USA"),
    ("USA", "USA"),
    ("US", "USA"),
    ("UK", "UK"),
    ("India", "India"),
    ("KSA", "Saudi Arabia"),
    ("Saudi", "Saudi Arabia"),
    ("Canada", "Canada"),
    ("Australia", "Australia"),
    ("Germany", "Germany"),
    ("France", "France"),
    ("Japan", "Japan"),
    ("China", "China"),
    ("Singapore", "Singapore"),
    ("Brazil", "Brazil"),
    ("Mexico", "Mexico"),
    ("Europe", "Europe"),
    ("Global", "Global"),
)
GEOGRAPHY_CURRENCIES = {
    "USA": "USD",
    "UK": "GBP",
    "India": "INR",
    "Saudi Arabia": "SAR",
    "Canada": "CAD",
    "Australia": "AUD",
    "Germany": "EUR",
    "France": "EUR",
    "Europe": "EUR",
    "Japan": "JPY",
    "China": "CNY",
    "Singapore": "SGD",
    "UAE": "AED",
    "New Zealand": "NZD",
    "South Africa": "ZAR",
}
CUSTOMER_SEGMENTS = (
    ("landlords", r"residential landlords?|commercial landlords?|landlords?"),
    ("property owners", r"property owners?|real estate owners?"),
    ("property investors", r"property investors?|real estate investors?"),
    ("tenants", r"tenants?|renters?"),
    ("commercial offices", r"commercial offices?"),
    ("offices", r"offices?|office buildings?"),
    ("small businesses", r"small businesses|SMBs?"),
    ("medium-sized businesses", r"medium[- ]sized businesses|mid[- ]sized businesses"),
    ("enterprises", r"enterprises?|large businesses"),
    ("retail stores", r"retail stores?|retailers"),
    ("restaurants", r"restaurants?|food service businesses"),
    ("hospitals", r"hospitals?"),
    ("clinics", r"clinics?"),
    ("hotels", r"hotels?|hospitality businesses"),
    ("schools", r"schools?"),
    ("universities", r"universities|colleges"),
    ("manufacturing plants", r"manufacturing plants?|factories"),
    ("households", r"households?|homes"),
    ("consumers", r"consumers?|individuals"),
)


def parse_question_locally(question: str) -> dict[str, Any]:
    """Extract common market details from a sentence without a network or API key."""
    if not isinstance(question, str) or not question.strip():
        return {"error": "Enter a market-sizing sentence first."}

    text = " ".join(question.strip().split())
    year_match = re.search(r"\b(?:19|20|21)\d{2}\b", text)
    geography_match = None
    geography = ""
    for alias, normalized in GEOGRAPHY_ALIASES:
        match = re.search(
            rf"(?<![A-Za-z]){re.escape(alias)}(?![A-Za-z])",
            text,
            flags=re.IGNORECASE,
        )
        if match:
            geography_match = match
            geography = normalized
            break
    if geography_match is None:
        geography_match = re.search(
            r"\b(?:in|across|within)\s+(?:the\s+)?"
            r"([A-Z][A-Za-z]+(?:[\s-]+[A-Z][A-Za-z]+){0,3})",
            text,
        )
        if geography_match:
            geography = geography_match.group(1).strip()

    currency_match = re.search(
        r"\b(USD|EUR|GBP|INR|SAR|CAD|AUD|JPY|CNY|SGD|AED|NZD|CHF|ZAR)\b",
        text,
        flags=re.IGNORECASE,
    )
    currency = currency_match.group(1).upper() if currency_match else ""
    if not currency:
        symbol_match = re.search(r"[$€£₹¥]", text)
        if symbol_match:
            currency = {
                "$": "USD",
                "€": "EUR",
                "£": "GBP",
                "₹": "INR",
                "¥": "JPY",
            }[symbol_match.group(0)]
        else:
            currency = GEOGRAPHY_CURRENCIES.get(geography, "")

    market_match = re.search(
        r"\b(?:total\s+addressable\s+market|TAM|market(?:\s+size|\s+sizing)?)"
        r"\s+(?:for|of)\s+(.+)",
        text,
        flags=re.IGNORECASE,
    )
    if not market_match:
        market_match = re.search(
            r"\b(?:industry|sector)\s+(?:of|for)\s+(.+)",
            text,
            flags=re.IGNORECASE,
        )

    body_start = market_match.start(1) if market_match else 0
    end_positions = [
        match.start()
        for match in (year_match, currency_match, geography_match)
        if match and match.start() >= body_start
    ]
    body_end = min(end_positions) if end_positions else len(text)
    if geography_match and geography_match.start() >= body_start:
        prefix = text[: geography_match.start()]
        geography_clause = re.search(
            r"\b(?:in|across|within)\s+(?:the\s+)?$",
            prefix,
            flags=re.IGNORECASE,
        )
        if geography_clause:
            body_end = min(body_end, geography_clause.start())

    body = text[body_start:body_end].strip(" ,.;:-")
    body = re.sub(
        r"\s+\b(?:in|across|within)\s+(?:the\s+)?$",
        "",
        body,
        flags=re.IGNORECASE,
    ).strip(" ,.;:-")
    body = re.sub(
        r"^(?:(?:what is|estimate|calculate|size|find|tell me)\s+)+",
        "",
        body,
        flags=re.IGNORECASE,
    )
    body = re.sub(r"^(?:the|a|an)\s+", "", body, flags=re.IGNORECASE).strip()

    customer_segment = ""
    sector = body
    for segment, pattern in CUSTOMER_SEGMENTS:
        match = re.search(
            rf"\bfor\s+(?:the\s+)?(?:{pattern})\b",
            body,
            flags=re.IGNORECASE,
        )
        if match:
            customer_segment = segment.title()
            sector = body[: match.start()].strip(" ,.;:-")
            break
    sector = re.sub(
        r"\s+(?:industry|sector|market)$",
        "",
        sector,
        flags=re.IGNORECASE,
    ).strip(" ,.;:-")

    return {
        "sector": sector,
        "geography": geography,
        "customer_segment": customer_segment,
        "base_year": int(year_match.group(0)) if year_match else None,
        "currency": currency,
        "method_used": "Local rule-based extraction",
    }


def parse_question(question: str) -> dict[str, Any]:
    """Use Gemini when configured, otherwise parse common phrasing locally."""
    if not isinstance(question, str) or not question.strip():
        return {"error": "Enter a market-sizing sentence first."}
    local_result = parse_question_locally(question)
    if not os.getenv("GEMINI_API_KEY"):
        return local_result

    result = _request_json(
        "Extract market-sizing context from the question. Return only a JSON object "
        'with exactly these fields: sector, geography, customer_segment, base_year, '
        "currency. Use concise strings for all fields; base_year must be a four-digit "
        "year as a string, or an empty string if the question does not specify it.",
        question,
        {
            "type": "object",
            "properties": {
                "sector": {"type": "string"},
                "geography": {"type": "string"},
                "customer_segment": {"type": "string"},
                "base_year": {"type": "string"},
                "currency": {"type": "string"},
            },
            "required": [
                "sector",
                "geography",
                "customer_segment",
                "base_year",
                "currency",
            ],
        },
    )
    if "error" in result:
        return {
            **local_result,
            "notice": f"{result['error']} Used local extraction instead.",
        }
    text_fields = ("sector", "geography", "customer_segment", "currency")
    required_fields = (*text_fields, "base_year")
    if any(field not in result for field in required_fields) or any(
        not isinstance(result.get(field), str) for field in text_fields
    ):
        return {
            **local_result,
            "notice": "Gemini returned invalid market details. Used local extraction instead.",
        }
    year_text = result["base_year"]
    if not isinstance(year_text, str):
        return {
            **local_result,
            "notice": "Gemini returned an invalid year. Used local extraction instead.",
        }
    if year_text:
        try:
            year = int(year_text)
        except ValueError:
            return {
                **local_result,
                "notice": "Gemini returned an invalid year. Used local extraction instead.",
            }
    else:
        year = None
    return {
        "sector": result["sector"],
        "geography": result["geography"],
        "customer_segment": result["customer_segment"],
        "base_year": year,
        "currency": result["currency"],
        "model_used": result["model_used"],
    }


def suggest_drivers(
    sector: str, geography: str, segment: str, year: int
) -> dict[str, Any]:
    """Suggest research inputs, all explicitly marked as unverified AI estimates."""
    result = _request_json(
        "Suggest a bottom-up market-sizing approach. Return a JSON object with "
        "recommended_method (string), formula (string), and inputs (array). Each "
        "input must have label (string), unit (string), suggested_value (number), "
        "value_range ({low: number, high: number}), reasoning (string), "
        'public_source_type (string), and type exactly "AI estimate - unverified". '
        "Never invent or provide URLs, citations, named reports, or specific sources. "
        "In public_source_type, name only the category of public source the user "
        "should check, such as a national business census. Mark every suggested "
        "number as an unverified estimate. Do not claim figures are researched.",
        json.dumps(
            {
                "sector": sector,
                "geography": geography,
                "customer_segment": segment,
                "base_year": year,
            }
        ),
        {
            "type": "object",
            "properties": {
                "recommended_method": {"type": "string"},
                "formula": {"type": "string"},
                "inputs": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "label": {"type": "string"},
                            "unit": {"type": "string"},
                            "suggested_value": {"type": "number"},
                            "value_range": {
                                "type": "object",
                                "properties": {
                                    "low": {"type": "number"},
                                    "high": {"type": "number"},
                                },
                                "required": ["low", "high"],
                            },
                            "reasoning": {"type": "string"},
                            "public_source_type": {"type": "string"},
                            "type": {"type": "string"},
                        },
                        "required": [
                            "label",
                            "unit",
                            "suggested_value",
                            "value_range",
                            "reasoning",
                            "public_source_type",
                            "type",
                        ],
                    },
                },
            },
            "required": ["recommended_method", "formula", "inputs"],
        },
    )
    if "error" in result:
        return result
    error = _validate_text_fields(result, ("recommended_method", "formula"))
    if error:
        return {"error": error}
    items = result.get("inputs")
    if not isinstance(items, list) or not items:
        return {"error": "Gemini response is missing a valid 'inputs' list."}

    required_text = ("label", "unit", "reasoning", "public_source_type")
    normalized_items = []
    for item in items:
        if not isinstance(item, dict):
            return {"error": "Each suggested input must be a JSON object."}
        error = _validate_text_fields(item, required_text)
        if error:
            return {"error": error}
        if item.get("type") != "AI estimate - unverified":
            return {"error": "Every suggested input must be marked AI estimate - unverified."}
        if any(
            "http://" in item[field].lower() or "https://" in item[field].lower()
            for field in ("reasoning", "public_source_type")
        ):
            return {"error": "Suggested inputs must not include URLs or citations."}
        suggested_value = item.get("suggested_value")
        value_range = item.get("value_range")
        if (
            isinstance(suggested_value, bool)
            or not isinstance(suggested_value, (int, float))
            or not math.isfinite(suggested_value)
            or not isinstance(value_range, dict)
            or any(
                isinstance(value_range.get(bound), bool)
                or not isinstance(value_range.get(bound), (int, float))
                or not math.isfinite(value_range[bound])
                for bound in ("low", "high")
            )
            or value_range["low"] > value_range["high"]
            or not value_range["low"] <= suggested_value <= value_range["high"]
        ):
            return {"error": "Suggested values and ranges must be valid finite numbers."}
        normalized_items.append(
            {
                "label": item["label"],
                "unit": item["unit"],
                "suggested_value": suggested_value,
                "value_range": {
                    "low": value_range["low"],
                    "high": value_range["high"],
                },
                "reasoning": item["reasoning"],
                "public_source_type": item["public_source_type"],
                "type": "AI estimate - unverified",
            }
        )
    return {
        "recommended_method": result["recommended_method"],
        "formula": result["formula"],
        "inputs": normalized_items,
        "model_used": result["model_used"],
    }


def explain_result(
    tam_results: dict[str, Any], inputs: list[dict[str, Any]]
) -> dict[str, str]:
    """Explain supplied TAM results without asking the model to recalculate."""
    result = _request_json(
        "Write a short, plain-English explanation of the supplied TAM result, its "
        "key assumptions, and biggest uncertainties. Do not calculate, derive, "
        "round, alter, or estimate any number. Use only the numbers supplied, and "
        "refer to values exactly as given. Return JSON with one non-empty string "
        'field named "explanation".',
        json.dumps({"tam_results": tam_results, "inputs": inputs}, default=str),
        {
            "type": "object",
            "properties": {"explanation": {"type": "string"}},
            "required": ["explanation"],
        },
    )
    if "error" in result:
        return result
    error = _validate_text_fields(result, ("explanation",))
    if error:
        return {"error": error}
    return {
        "explanation": result["explanation"],
        "model_used": result["model_used"],
    }
