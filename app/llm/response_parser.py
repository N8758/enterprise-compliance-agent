"""
Utilities for parsing and validating LLM responses.

The LLM may return:
- plain text
- JSON
- JSON wrapped in markdown code fences

This module normalizes those responses so that LangGraph
agents can safely consume them.
"""

import json
import re
from typing import Any


class LLMResponseParser:
    """
    Parse and validate responses returned by an LLM.
    """

    # ============================================================
    # TEXT
    # ============================================================

    @staticmethod
    def extract_text(
        response: Any,
    ) -> str:
        """
        Extract text from a provider response.

        Supports:
        - plain strings
        - dictionaries containing "content"
        - provider objects exposing "text"
        """

        if response is None:
            return ""

        if isinstance(response, str):
            return response.strip()

        if isinstance(response, dict):
            content = response.get(
                "content"
            )

            if content is not None:
                return str(content).strip()

            text = response.get(
                "text"
            )

            if text is not None:
                return str(text).strip()

        text = getattr(
            response,
            "text",
            None,
        )

        if text is not None:
            return str(text).strip()

        return str(response).strip()

    # ============================================================
    # JSON
    # ============================================================

    @staticmethod
    def parse_json(
        response: Any,
    ) -> dict[str, Any]:
        """
        Parse JSON returned by an LLM.

        Handles:

        {
            "flags": []
        }

        and:

        ```json
        {
            "flags": []
        }
        ```
        """

        text = LLMResponseParser.extract_text(
            response
        )

        if not text:
            raise ValueError(
                "LLM response is empty."
            )

        cleaned = (
            LLMResponseParser
            .remove_code_fences(text)
        )

        try:
            parsed = json.loads(
                cleaned
            )

        except json.JSONDecodeError:
            extracted = (
                LLMResponseParser
                .extract_json_object(
                    cleaned
                )
            )

            if extracted is None:
                raise ValueError(
                    "Could not parse JSON from "
                    "LLM response."
                )

            try:
                parsed = json.loads(
                    extracted
                )

            except json.JSONDecodeError as exc:
                raise ValueError(
                    "Invalid JSON returned by LLM."
                ) from exc

        if not isinstance(
            parsed,
            dict,
        ):
            raise ValueError(
                "Expected LLM JSON response to "
                "be an object."
            )

        return parsed

    # ============================================================
    # COMPLIANCE RESPONSE
    # ============================================================

    @staticmethod
    def parse_compliance_response(
        response: Any,
    ) -> dict[str, Any]:
        """
        Parse the compliance verifier response.

        Expected:

        {
            "is_compliant": true,
            "flags": [],
            "confidence": 0.92,
            "reason": "..."
        }
        """

        data = (
            LLMResponseParser
            .parse_json(response)
        )

        is_compliant = data.get(
            "is_compliant",
            False,
        )

        flags = data.get(
            "flags",
            [],
        )

        confidence = data.get(
            "confidence",
            0.0,
        )

        reason = data.get(
            "reason",
            "",
        )

        # --------------------------------------------------------
        # Normalize is_compliant
        # --------------------------------------------------------

        if isinstance(
            is_compliant,
            str,
        ):
            is_compliant = (
                is_compliant.lower()
                in {
                    "true",
                    "yes",
                    "1",
                }
            )

        else:
            is_compliant = bool(
                is_compliant
            )

        # --------------------------------------------------------
        # Normalize flags
        # --------------------------------------------------------

        if isinstance(
            flags,
            str,
        ):
            flags = [
                flag.strip()
                for flag in flags.split(",")
                if flag.strip()
            ]

        elif not isinstance(
            flags,
            list,
        ):
            flags = []

        flags = [
            str(flag).strip()
            for flag in flags
            if str(flag).strip()
        ]

        # --------------------------------------------------------
        # Normalize confidence
        # --------------------------------------------------------

        try:
            confidence = float(
                confidence
            )

        except (
            TypeError,
            ValueError,
        ):
            confidence = 0.0

        confidence = max(
            0.0,
            min(
                1.0,
                confidence,
            ),
        )

        # --------------------------------------------------------
        # Normalize reason
        # --------------------------------------------------------

        reason = str(
            reason or ""
        ).strip()

        return {
            "is_compliant": is_compliant,
            "flags": flags,
            "confidence": round(
                confidence,
                4,
            ),
            "reason": reason,
        }

    # ============================================================
    # ESCALATION EMAIL
    # ============================================================

    @staticmethod
    def parse_escalation_email(
        response: Any,
    ) -> dict[str, str]:
        """
        Parse an escalation email response.

        Expected:

        Subject:
        ...

        Body:
        ...
        """

        text = (
            LLMResponseParser
            .extract_text(response)
        )

        if not text:
            return {
                "subject": "",
                "body": "",
            }

        subject_match = re.search(
            r"(?im)^Subject\s*:\s*(.+)$",
            text,
        )

        body_match = re.search(
            r"(?is)^Body\s*:\s*(.*)$",
            text,
        )

        subject = (
            subject_match.group(1).strip()
            if subject_match
            else "Compliance Review Required"
        )

        body = (
            body_match.group(1).strip()
            if body_match
            else text
        )

        return {
            "subject": subject,
            "body": body,
        }

    # ============================================================
    # JSON CODE FENCES
    # ============================================================

    @staticmethod
    def remove_code_fences(
        text: str,
    ) -> str:
        """
        Remove Markdown JSON code fences.

        Converts:

        ```json
        {"test": true}
        ```

        into:

        {"test": true}
        """

        text = text.strip()

        text = re.sub(
            r"^```(?:json)?\s*",
            "",
            text,
            flags=re.IGNORECASE,
        )

        text = re.sub(
            r"\s*```$",
            "",
            text,
        )

        return text.strip()

    # ============================================================
    # JSON OBJECT EXTRACTION
    # ============================================================

    @staticmethod
    def extract_json_object(
        text: str,
    ) -> str | None:
        """
        Extract the first complete JSON object from text.

        Useful when an LLM writes something like:

        Here is the result:

        {
            "flags": []
        }

        Hope this helps.
        """

        start = text.find(
            "{"
        )

        if start == -1:
            return None

        depth = 0
        in_string = False
        escaped = False

        for index in range(
            start,
            len(text),
        ):

            character = text[index]

            if escaped:
                escaped = False
                continue

            if character == "\\":
                escaped = True
                continue

            if character == '"':
                in_string = not in_string
                continue

            if in_string:
                continue

            if character == "{":
                depth += 1

            elif character == "}":
                depth -= 1

                if depth == 0:
                    return text[
                        start : index + 1
                    ]

        return None

    # ============================================================
    # ANSWER CLEANING
    # ============================================================

    @staticmethod
    def clean_answer(
        response: Any,
    ) -> str:
        """
        Clean a generated answer before returning it
        to the user.
        """

        text = (
            LLMResponseParser
            .extract_text(response)
        )

        if not text:
            return ""

        # Remove accidental answer labels.
        text = re.sub(
            r"^\s*Answer\s*:\s*",
            "",
            text,
            flags=re.IGNORECASE,
        )

        # Normalize excessive whitespace.
        text = re.sub(
            r"\n{3,}",
            "\n\n",
            text,
        )

        text = re.sub(
            r"[ \t]+",
            " ",
            text,
        )

        return text.strip()

    # ============================================================
    # SOURCE EXTRACTION
    # ============================================================

    @staticmethod
    def extract_sources(
        response: Any,
    ) -> list[str]:
        """
        Extract source lines from an answer.

        Example:

        Sources:
        - contract.pdf — page 12
        - policy.pdf — page 4
        """

        text = (
            LLMResponseParser
            .extract_text(response)
        )

        if not text:
            return []

        sources: list[str] = []

        source_section = re.search(
            r"(?is)Sources?\s*:\s*(.*)$",
            text,
        )

        if not source_section:
            return []

        section = source_section.group(1)

        for line in section.splitlines():
            line = line.strip()

            line = re.sub(
                r"^[-*•]\s*",
                "",
                line,
            )

            if line:
                sources.append(line)

        return sources

    # ============================================================
    # VALIDATION
    # ============================================================

    @staticmethod
    def validate_answer(
        answer: str,
    ) -> tuple[bool, str]:
        """
        Validate that an answer is usable.

        Returns:

        (True, "")
        or
        (False, "reason")
        """

        if not answer or not answer.strip():
            return (
                False,
                "LLM returned an empty answer.",
            )

        if len(
            answer.strip()
        ) < 3:
            return (
                False,
                "LLM answer is too short.",
            )

        return (
            True,
            "",
        )


# ================================================================
# SHARED PARSER
# ================================================================

_response_parser: LLMResponseParser | None = None


def get_response_parser() -> LLMResponseParser:
    """
    Return a shared response parser.
    """

    global _response_parser

    if _response_parser is None:
        _response_parser = LLMResponseParser()

    return _response_parser


# ================================================================
# CONVENIENCE FUNCTIONS
# ================================================================

def parse_json_response(
    response: Any,
) -> dict[str, Any]:
    """
    Convenience function for JSON parsing.
    """

    return (
        get_response_parser()
        .parse_json(response)
    )


def parse_compliance_response(
    response: Any,
) -> dict[str, Any]:
    """
    Convenience function for compliance parsing.
    """

    return (
        get_response_parser()
        .parse_compliance_response(
            response
        )
    )


def clean_llm_answer(
    response: Any,
) -> str:
    """
    Convenience function for answer cleaning.
    """

    return (
        get_response_parser()
        .clean_answer(response)
    )


def parse_escalation_email(
    response: Any,
) -> dict[str, str]:
    """
    Convenience function for parsing an escalation email.
    """

    return (
        get_response_parser()
        .parse_escalation_email(response)
    )