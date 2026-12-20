# Public-release checklist

This repository is intentionally data-free. The following checks apply before
pushing or making the repository public:

- [ ] Confirm that `git ls-files` contains only code, documentation, license
      and citation files.
- [ ] Confirm that no `data/`, `results/` or `figures/` directory is tracked.
- [ ] Confirm that the git history contains no raw or derived data.
- [ ] Confirm that no provider workbooks, station-level data files, model
      outputs, result JSON files or derived time series are present.
- [ ] Check the code and documentation for local absolute paths or
      provider-identifying records.
- [ ] Add the repository URL to the manuscript's Data availability statement
      and align the statement with the data-use policy.
- [ ] Confirm the author list and correspondence in `CITATION.cff`.
- [ ] Confirm the code license (`LICENSE`) and the data-use notice
      (`DATA_LICENSE.md`).
- [ ] Create the remote repository and push the `main` branch.
