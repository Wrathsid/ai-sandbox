# VS Code Extensions Installation Guide

Since the `code` command is not available in your PowerShell environment, you'll need to install the extensions manually through VS Code's UI.

## Method 1: Install via Extension Panel (Recommended)

1. Open VS Code
2. Click on the Extensions icon in the left sidebar (or press `Ctrl+Shift+X`)
3. Search for and install each of these extensions:

### Extensions to Install

1. **Better Comments** by Aaron Bond
   - Extension ID: `aaron-bond.better-comments`
   - Search: "Better Comments"

2. **Error Lens** by Alexander
   - Extension ID: `usernamehw.errorlens`
   - Search: "Error Lens"

3. **GitLens** by GitKraken
   - Extension ID: `eamodio.gitlens`
   - Search: "GitLens"

4. **Prettier - Code formatter** by Prettier
   - Extension ID: `esbenp.prettier-vscode`
   - Search: "Prettier"

5. **Tailwind CSS IntelliSense** by Tailwind Labs
   - Extension ID: `bradlc.vscode-tailwindcss`
   - Search: "Tailwind CSS IntelliSense"

6. **CSS Peek** by Pranay Prakash
   - Extension ID: `pranaygp.vscode-css-peek`
   - Search: "CSS Peek"

7. **Markdown All in One** by Yu Zhang
   - Extension ID: `yzhang.markdown-all-in-one`
   - Search: "Markdown All in One"

8. **AWS Toolkit** by Amazon Web Services
   - Extension ID: `amazonwebservices.aws-toolkit-vscode`
   - Search: "AWS Toolkit"

## Method 2: Install via Command (if VS Code is added to PATH)

If you want to use the command line, first add VS Code to your system PATH:

1. Search for "Edit the system environment variables" in Windows
2. Click "Environment Variables"
3. Under "System variables", select "Path" and click "Edit"
4. Add: `C:\Program Files\Microsoft VS Code\bin` (or your VS Code installation path)
5. Restart PowerShell/Terminal

Then run these commands:

```powershell
code --install-extension aaron-bond.better-comments
code --install-extension usernamehw.errorlens
code --install-extension eamodio.gitlens
code --install-extension esbenp.prettier-vscode
code --install-extension bradlc.vscode-tailwindcss
code --install-extension pranaygp.vscode-css-peek
code --install-extension yzhang.markdown-all-in-one
code --install-extension amazonwebservices.aws-toolkit-vscode
```

## What Each Extension Does

- **Better Comments**: Color-coded comments for better code organization
- **Error Lens**: Show errors inline in your code
- **GitLens**: Enhanced Git capabilities and blame annotations
- **Prettier**: Automatic code formatting
- **Tailwind CSS IntelliSense**: Autocomplete for Tailwind classes
- **CSS Peek**: Jump to CSS definitions from HTML
- **Markdown All in One**: Markdown shortcuts and preview
- **AWS Toolkit**: AWS resource management from VS Code
