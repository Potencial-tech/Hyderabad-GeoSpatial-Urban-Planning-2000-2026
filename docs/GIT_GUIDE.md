# Git workflow

The repository is confirmed to exist at `Potencial-tech/Hyderabad-GeoSpatial-Urban-Planning-2000-2026`, with an empty `main` branch at the time this package was prepared. The authenticated GitHub connector reports push permission for the repository. The local package is staged for a normal authenticated Git push from the user's Windows machine; no browser credential or token is embedded.

## Recommended
1. Extract this ZIP to a stable local directory, e.g. `D:\Research\Hyderabad-GeoSpatial-Urban-Planning-2000-2026`.
2. Review `.gitignore` to confirm raw/private/large data are excluded.
3. Run `SETUP_AND_GIT_PUSH_WINDOWS.bat` or the PowerShell script.
4. Complete GitHub authentication in the browser if Git Credential Manager prompts.
5. Inspect `git status` and the staged file list before approving the commit/push prompt.

## Manual commands
```bash
git init
git branch -M main
git remote add origin https://github.com/Potencial-tech/Hyderabad-GeoSpatial-Urban-Planning-2000-2026.git
git add .
git status --short
git commit -m "Add reproducible Hyderabad urban planning research workspace"
git push -u origin main
```

If `origin` already exists:
```bash
git remote set-url origin https://github.com/Potencial-tech/Hyderabad-GeoSpatial-Urban-Planning-2000-2026.git
```

Do not commit `.env`, credentials, raw datasets, personal information, or source files whose licence does not permit redistribution.
