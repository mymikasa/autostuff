"""Tests for node error short-circuit behavior and basic logic."""

import pytest

from app.agents.nodes import (
    load_context,
    smart_filter,
    check_incremental,
    run_security_scan,
    review_files,
    synthesize,
    persist_results,
)


def _state_with_error():
    return {"error": "something went wrong"}


@pytest.mark.asyncio
async def test_load_context_skips_on_error():
    result = await load_context(_state_with_error())
    assert result["review_rules"] == ""
    assert result["codebase_knowledge"] == []


@pytest.mark.asyncio
async def test_smart_filter_skips_on_error():
    result = await smart_filter(_state_with_error())
    assert result["files_to_review"] == []


@pytest.mark.asyncio
async def test_check_incremental_skips_on_error():
    result = await check_incremental(_state_with_error())
    assert result["files_needing_review"] == []


@pytest.mark.asyncio
async def test_run_security_scan_skips_on_error():
    result = await run_security_scan(_state_with_error())
    assert result["security_findings"] == []


@pytest.mark.asyncio
async def test_review_files_skips_on_error():
    result = await review_files(_state_with_error())
    assert result["file_reviews"] == []


@pytest.mark.asyncio
async def test_synthesize_skips_on_error():
    result = await synthesize(_state_with_error())
    assert result["inline_comments"] == []
    assert result["review_event"] == "COMMENT"


@pytest.mark.asyncio
async def test_persist_results_skips_on_error():
    result = await persist_results(_state_with_error())
    assert result == {}


@pytest.mark.asyncio
async def test_smart_filter_empty_files():
    result = await smart_filter({"changed_files": []})
    assert result["files_to_review"] == []
    assert result["files_skipped"] == []


@pytest.mark.asyncio
async def test_review_files_empty_list():
    result = await review_files({"files_needing_review": [], "files_to_review": []})
    assert result["file_reviews"] == []


@pytest.mark.asyncio
async def test_synthesize_no_reviews():
    result = await synthesize({"file_reviews": []})
    assert result["review_event"] == "APPROVE"
    assert "No issues" in result["summary"]
