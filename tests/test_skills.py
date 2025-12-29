from pathlib import Path
from snowsql_aiguide.skills import list_skill_metadata, get_skill_content, SkillConfig

def test_list_skills():
    # Use the default skills directory which should point to src/snowsql_aiguide/skills
    skills = list_skill_metadata()
    skill_names = [s["name"] for s in skills]
    
    assert "query-tuning" in skill_names
    assert "recursive-ctes" in skill_names
    assert "table-design" in skill_names

def test_get_new_skill_content():
    skill = get_skill_content("recursive-ctes")
    assert skill is not None
    assert skill["name"] == "recursive-ctes"
    assert "Recursive Common Table Expressions" in skill["description"]
    assert "UNION ALL" in skill["content"]

def test_get_updated_skill_content():
    skill = get_skill_content("query-tuning")
    assert skill is not None
    assert "Static Inspection" in skill["content"]
    assert "EXPLAIN" in skill["content"]  # It's still there, but secondary
