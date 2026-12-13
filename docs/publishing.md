# Publishing checklist

Create a new public GitHub repository named `qa-evidence-kit` (or another available name). Do not initialize it with a README or license. Extract the ZIP and upload the contents of its top-level folder, including hidden `.github` and `.gitignore` files. Git CLI is recommended to preserve hidden files. Review the files and license before publishing. Run CI and address any failures. Enable private vulnerability reporting. Create a v0.1.0 preview release only after reviewing the results. Maintain the project and gather genuine feedback before claiming ecosystem impact.

```sh
git init
git add .
git commit -m "Initial QA Evidence Kit preview"
git branch -M main
git remote add origin https://github.com/olcayer/qa-evidence-kit.git
git push -u origin main
```

The remote is an intended destination, not a verified existing repository. Authentication is required. Never commit API keys or private reports.
