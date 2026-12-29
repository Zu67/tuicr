#!/usr/bin/env python3
# Covers #1118: file_list_position = "top" stacks the file list above the diff at full width, so nested names stay
# readable in a narrow pane. The comment navigator stays usable under the list; hide/show and mouse clicks follow
# the stacked hit areas.
from e2e import Scenario, because, repos, scenario


@scenario
def main(s: Scenario) -> None:
    repo = repos.empty_repo(s.dir / "repo")
    repos.write(repo / "src/deeply/nested/module/very_long_file_name.rs", "one\n")
    repos.write(repo / "notes.txt", "one\n")
    repos.git(repo, "add", "-A")
    repos.git(repo, "commit", "-qm", "base")
    repos.write(repo / "src/deeply/nested/module/very_long_file_name.rs", "two\n")
    repos.write(repo / "notes.txt", "two\n")
    repos.write(s.dir / "config" / "tuicr" / "config.toml", 'file_list_position = "top"\n')
    # 60 columns is under the 100-column left/right startup hide, and a fifth of 60 cannot hold the nested name.
    tui = s.start("-w", cwd=repo, cols=60, rows=45, keep=True)
    with because("file list is not stacked above the diff with file_list_position = top"):
        tui.wait_for(r"^┌ Files · 0/2")
    scr = tui.screen()
    files_line = next(ln for ln in scr.split("\n") if "Files · 0/2" in ln)
    assert "┐┌" not in files_line, f"file list is beside the diff, not above it\n{scr}"
    assert files_line.rstrip().endswith("┐"), f"file list does not span the pane\n{files_line!r}"
    assert files_line.count("─") > 20, f"file list is still a narrow sidebar\n{files_line!r}"
    with because("nested file name is clipped in the top list"):
        tui.wait_for(r"▢ M very_long_file_name\.rs")
    # h/l stay in the diff: the list is above it, not beside it
    diff_hint, tree_hint = r"j/k scroll · \{/\} file", r"j/k move · ↵ open"
    tui.keys("Escape").wait_for(diff_hint)
    tui.keys(";h").settle().wait_for(diff_hint)
    tui.keys(";l").settle().wait_for(diff_hint)
    tui.keys(";k").wait_for(tree_hint)
    tui.keys(";j").wait_for(diff_hint)
    tui.keys(";e").wait_gone("Files · 0/2")
    tui.keys(";e").wait_for(r"^┌ Files · 0/2")
    tui.comment("stacked navigator", key="C")
    with because("comment navigator is missing under the top file list"):
        tui.wait_for(r"^┌ Comments · 1/1")
    comments_line = next(ln for ln in tui.screen().split("\n") if "Comments · 1/1" in ln)
    assert "┐┌" not in comments_line, f"comment navigator is not full width\n{tui.screen()}"
    # click the notes.txt tree row (filename-only in the list) to jump the diff there
    scr = tui.screen()
    notes_row = next(i for i, ln in enumerate(scr.split("\n"), start=1) if "▢ M notes.txt" in ln)
    tui.click(4, notes_row).wait_for(r"┌ notes\.txt ")
    tui.quit()
