"""Unit tests for OutputParser"""

import pytest
from dual_claude.parser import OutputParser


def test_plan_extraction():
    """Test plan parsing from output"""
    output = """Here's my plan:
1. Create app.py
2. Add routes
3. Write tests

How would you like to proceed?"""

    plan = OutputParser.parse_plan(output)
    assert len(plan['steps']) == 3
    assert plan['steps'][0] == 'Create app.py'
    assert plan['steps'][1] == 'Add routes'
    assert plan['steps'][2] == 'Write tests'
    assert plan['has_approval_menu']


def test_plan_extraction_no_menu():
    """Test plan parsing without approval menu"""
    output = """Here's my plan:
1. Create app.py
2. Add routes
3. Write tests"""

    plan = OutputParser.parse_plan(output)
    assert len(plan['steps']) == 3
    assert not plan['has_approval_menu']


def test_extract_plan_text():
    """Test extracting plan text"""
    output = """Here's my plan:
I will create a REST API with the following steps:
1. Set up project
2. Add authentication

How would you like to proceed?"""

    plan_text = OutputParser.extract_plan_text(output)
    assert plan_text is not None
    assert "REST API" in plan_text
    assert "1." in plan_text


def test_pm_decision_parsing_approve_auto():
    """Test parsing PM decision for auto approval"""
    pm_output = "APPROVE_AUTO - This plan looks great and follows best practices!"
    decision = OutputParser.parse_pm_decision(pm_output)

    assert decision['action'] == 'APPROVE_AUTO'
    assert decision['menu_choice'] == '2'
    assert 'great' in decision['feedback'].lower()


def test_pm_decision_parsing_approve_manual():
    """Test parsing PM decision for manual approval"""
    pm_output = "APPROVE_MANUAL - The plan is good but I want to review each step."
    decision = OutputParser.parse_pm_decision(pm_output)

    assert decision['action'] == 'APPROVE_MANUAL'
    assert decision['menu_choice'] == '1'


def test_pm_decision_parsing_reject():
    """Test parsing PM decision for rejection"""
    pm_output = "REJECT - This approach has fundamental security flaws."
    decision = OutputParser.parse_pm_decision(pm_output)

    assert decision['action'] == 'REJECT'
    assert decision['menu_choice'] == '3'


def test_pm_decision_parsing_revise():
    """Test parsing PM decision for revision"""
    pm_output = "REVISE - Please add error handling and input validation."
    decision = OutputParser.parse_pm_decision(pm_output)

    assert decision['action'] == 'REVISE'
    assert decision['menu_choice'] == pm_output


def test_pm_decision_parsing_default():
    """Test default parsing when keywords are unclear"""
    pm_output = "This looks okay I guess."
    decision = OutputParser.parse_pm_decision(pm_output)

    # Should default to manual approval for safety
    assert decision['action'] == 'APPROVE_MANUAL'
    assert decision['menu_choice'] == '1'
