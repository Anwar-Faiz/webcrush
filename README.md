# webcrush

**Minify (and optionally obfuscate) every HTML, CSS and JavaScript file in a folder with one command.**
**Developed and Copyright 2026 by : Mohd Anwar Jamal Faiz**

```
python webcrush.py my-site
```

webcrush is a single Python file. Point it at your website folder and it creates a compact, hard-to-read copy that's ready to deploy, while your original files stay untouched.

---

## Features

- **Whole folder, one command.** Processes every `.html`, `.htm`, `.css`, `.js`, `.mjs` and `.cjs` file in the folder and all its subfolders.
- **Non-destructive by default.** Output goes to a new folder (`<folder>_min`) next to the original.
- **Complete output.** Images, fonts and all other files are copied over unchanged, so the output folder is a full, deployable site.
- **HTML minification**, including CSS and JavaScript written inline in your pages.
- **CSS minification:** comments and whitespace removed, values shortened.
- **JavaScript minification with variable renaming** (via [terser](https://terser.org), when Node.js is installed).
- **Optional obfuscation mode** for JavaScript (via [javascript-obfuscator](https://github.com/javascript-obfuscator/javascript-obfuscator)).
- **Skips what it should:** already-minified files (`*.min.js`, `*.min.css`), `node_modules`, `.git`, `__pycache__`, `venv` and `.venv`.
- **Size report** for every file and a total at the end.
- **Graceful fallbacks:** if Node.js is missing or can't process a file, webcrush uses its built-in Python minifiers instead of failing.

---

## Two modes

### 1. Minify (default)

```
python webcrush.py my-site
```

Removes comments, whitespace and line breaks, shortens CSS, and renames local JS variables. Files typically shrink by **30 to 70%**.

```js
// Before
function calculateTotalPrice(itemPrices, taxRate) {
    let runningSubtotal = 0;
    for (const singlePrice of itemPrices) {
        runningSubtotal += singlePrice;
    }
    const computedTax = runningSubtotal * taxRate;
    return runningSubtotal + computedTax;
}

// After
function calculateTotalPrice(c,l){let o=0;for(const l of c)o+=l;return o+o*l}
```

### 2. Obfuscate

```
python webcrush.py my-site --obfuscate
```

Does everything above, and additionally obfuscates all JavaScript (both `.js` files and inline scripts):

- **String encoding:** text in your code is moved into an encoded lookup table.
- **Control-flow flattening:** function logic is restructured into a hard-to-follow form.
- **Meaningless identifiers** such as `_0x45a180`.

The result is still valid JavaScript, so browsers run it exactly like the original. Global function names are kept, so `onclick="myFunction()"` handlers in your HTML keep working. Requires Node.js.

### Trade-offs

| | Minify (default) | Obfuscate |
| --- | --- | --- |
| JS file size | Much smaller | 3 to 6× **larger** than the original |
| Run speed | Same as original | Somewhat slower |
| SEO | No effect | No effect (HTML is only minified) |
| Readability | Hard | Very hard |
| Node.js | Optional (enables variable renaming) | Required |

Use obfuscate mode when making your JavaScript hard to copy matters more than file size, and avoid it for performance-critical code such as games or heavy animations.

> **Note on HTML:** HTML is minified, not obfuscated. The browser needs readable markup to render the page, and tricks that encode the whole page hurt SEO, slow down loading, and can get your site flagged by browsers and antivirus tools.

---

## Installation

### Requirements

- **Python 3.9 or newer**
- Three Python libraries: `minify-html`, `rjsmin`, `rcssmin`
- **Node.js** (optional for the default mode, required for `--obfuscate`)

### 1. Download webcrush

Download [`webcrush.py`](https://github.com/<your-username>/webcrush/blob/main/webcrush.py) (click **Download raw file**), or clone the repository:

```
git clone https://github.com/<your-username>/webcrush.git
cd webcrush
```

### 2. Install Python, the libraries and Node.js

<details open>
<summary><b>Windows</b></summary>

Open **PowerShell** and run:

```powershell
winget install Python.Python.3.13
winget install OpenJS.NodeJS.LTS
```

Close PowerShell and open a **new** window, then:

```powershell
python --version
python -m pip install -r requirements.txt
```

(If you only downloaded `webcrush.py`, use `python -m pip install minify-html rjsmin rcssmin` instead.)

> **If `python` opens the Microsoft Store or does nothing:** Windows ships with placeholder "App execution aliases". Either use the Python launcher `py` instead of `python` everywhere (for example `py webcrush.py my-site`), or turn the aliases off in **Settings → Apps → Advanced app settings → App execution aliases** (switch off *App Installer python.exe* and *python3.exe*) and open a new PowerShell window.

</details>

<details>
<summary><b>macOS</b></summary>

Using [Homebrew](https://brew.sh):

```bash
brew install python node
python3 -m pip install -r requirements.txt
```

Use `python3` instead of `python` in the commands below. If pip refuses with an "externally managed environment" error, create a virtual environment first:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

</details>

<details>
<summary><b>Linux</b></summary>

Python 3 is usually preinstalled. Install Node.js from your package manager or [nodejs.org](https://nodejs.org), e.g. on Debian/Ubuntu:

```bash
sudo apt install python3 python3-venv nodejs npm
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Use `python3` instead of `python` if you're not inside the virtual environment.

</details>

You don't need to install terser or javascript-obfuscator yourself. webcrush fetches them automatically through `npx` the first time they're needed, so the first run takes a little longer.

---

## Usage

```
python webcrush.py <folder> [options]
```

### Examples

```powershell
# Minify into my-site_min (default)
python webcrush.py my-site

# Windows path, with a custom output folder
python webcrush.py C:\projects\my-site -o C:\projects\dist

# Obfuscate JavaScript as well
python webcrush.py my-site --obfuscate

# Paths with spaces need quotes
python webcrush.py "C:\My Projects\my site"
```

### Sample output

```
  css/style.css  84 -> 55 bytes  (-35%)
  index.html  519 -> 310 bytes  (-40%)
  js/app.js  364 -> 127 bytes  (-65%)

Processed 3 files: 967 -> 492 bytes (-49%).
Output: C:\projects\my-site_min
```

### Options

| Option | Description |
| --- | --- |
| `folder` | The folder containing your website files (required) |
| `-o DIR`, `--out DIR` | Output folder (default: `<folder>_min` next to the input folder). Must be outside the input folder, and is **replaced** if it already exists |
| `--in-place` | Overwrite the original files instead of creating a copy. **Back up first!** |
| `--no-mangle` | Minify JavaScript but keep original variable names |
| `--obfuscate` | Also obfuscate JavaScript (requires Node.js) |
| `-q`, `--quiet` | Print nothing except errors |
| `-V`, `--version` | Show the version and exit |
| `-h`, `--help` | Show help and exit |

The exit code is `0` on success and `1` if any file couldn't be processed (those files are listed at the end of the run).

---

## A word on code protection

Minification and obfuscation are **deterrents, not secrecy**. They make your code tedious to read and reuse, which stops casual copying, but anything a browser runs is downloaded to the visitor's machine and can eventually be understood by someone determined.

**Never put secrets in front-end code.** API keys, passwords and private business logic belong on a server.

---

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `python` opens the Microsoft Store | See the Windows note above, or use `py` |
| `ModuleNotFoundError: No module named 'minify_html'` | Run `python -m pip install minify-html rjsmin rcssmin` |
| `note: Node.js not found` | Install Node.js and open a new terminal. Without it, JS is still minified but variables aren't renamed and `--obfuscate` is skipped |
| First run is slow | `npx` is downloading terser / javascript-obfuscator. Later runs are faster |
| Something broke after minifying | Run with `--no-mangle`, and open an issue with the file that broke |

---

## Contributing

Bug reports and pull requests are welcome! Please open an [issue](https://github.com/<your-username>/webcrush/issues) describing the problem, ideally with a small HTML/CSS/JS file that reproduces it.

## License

[MIT](LICENSE)
