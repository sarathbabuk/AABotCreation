# Automation Anywhere Bot Studio — BRD to Bot Generator

Enterprise tool that translates Business Requirements Documents (BRDs) into import-ready Automation Anywhere Automation 360 (A360) bot packages (.zip).

The generator produces **>= 50% of the automation process scaffolding**, including:
- **Enterprise Error Handling:** Top-level `ErrorHandler.try` and `ErrorHandler.catch` blocks capturing `BotException`, line numbers, and error messages.
- **Process Step Architecture:** Structured `Step.step` containers (Initialization, Input Validation, Core Transaction Logic, Notifications).
- **Standard Enterprise Variables:** Scoped variables adhering to Hungarian notation (`dictConfig`, `sErrorMessage`, `nErrorLineNumber`, `sBotStatus`, `sExcelFilePath`, `sEmailRecipient`, etc.).
- **Core Action Scaffolding:** `Comment`, `Logger.log`, `Folder.createFolder`, `If.if` (fileExists), `File.copyFiles`, `Excel_MS.OpenSpreadsheet`, `Excel_MS.CloseSpreadsheet`, `Loop`, `TaskBot.runTask`, `Email.sendMail`, and `MessageBox`.
- **A360 Control Room Compliance:** Automatically packages `manifest.json`, the taskbot AST, and all corresponding `.jar` package command files extracted from the Control Room export (`Exp1` or `Exp1.zip`).

---

## Architecture Overview

```
BRD / Requirement (.txt / .md / .docx)
               │
               ▼
   [ brd_synthesizer.py ] ── (NLP & Keyword Analysis + Structure Synthesis)
               │
               ▼
   [ aa_model.py ] ────────── (Action Schemas, Attribute Models & AST Builders)
               │
               ▼
   [ aa_generator.py ] ────── (Taskbot AST + Manifest + JAR Dependencies)
               │
               ▼
   Import-Ready A360 ZIP Package (Directly importable into Control Room)
```

---

## Quick Start

### 1. Web Studio
Run the web application:
```powershell
python app.py
```
Open **http://127.0.0.1:8765** in your browser.
1. Paste your BRD or click **"Load Sample BRD"** (or upload a `.docx` / `.md` / `.txt`).
2. Click **"⚡ Synthesize Bot Structure"** to preview the process steps, variables, and action pills.
3. Click **"📦 Download Import-Ready A360 Bot Package (.zip)"**.

### 2. Command Line Interface (CLI)
You can synthesize and generate bot packages directly from the CLI:

```powershell
# Generate a bot package from a BRD document
python aa_tool.py generate-brd ..\Exp1 my_requirement.txt MyInvoiceBot.zip --name MyInvoiceBot

# Validate the generated ZIP archive
python aa_tool.py validate MyInvoiceBot.zip
```

### 3. Running Unit Tests
```powershell
python -m unittest test_app.py
python -m unittest test_brd_generator.py
```

---

## Control Room Import Instructions

1. Log into your Automation Anywhere Control Room.
2. Navigate to **Automation** -> **Private Workspace**.
3. Click the **Import Bots** icon and select the downloaded `.zip` file.
4. If prompted for conflicts, choose *Skip* or *Overwrite* depending on your environment.
5. Open the bot in the **Bot Workbench**:
   - All comments, steps, logging, error handlers, and variables will be laid out in the visual canvas.
   - RPA developers can now complete the remaining business details (Credentials, specific UI selectors, API keys).
