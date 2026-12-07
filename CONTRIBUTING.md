# Contributing
 
This page covers how the team works together. For setup, see the
[README](README.md#getting-started).
 
## Team workflow
 
- **Branches:** one branch per piece of work, named `m2/acoustic-features`, `m5/indicator-rules`, and so on. Open a pull request into `main`.
- **Reviews:** at least one teammate reviews before merging. Keep pull requests small.
- **Tests:** run `pytest` before every pull request. Add a test for anything new.
- **Contracts:** do not change `contracts.py` without telling the whole team.
- **Config over code:** thresholds, filler lists, pause length and abstain limits live in `config/`.
- **Modules stay independent:** each of M2, M3, M4 and M5 runs on its own from the command line and exchanges data only through the contract dicts.
- **No data in Git:** check `git status` before committing; nothing under `data/` should appear.
 
## Replacing a stub
 
1. Implement the function and keep the return shape defined in `contracts.py`.
2. Remove `"stub": True` from the result.
3. Add or update tests in `tests/`.
4. Run `pytest`, then open a pull request.
