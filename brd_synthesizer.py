"""BRD Semantic Synthesizer.
Analyzes freeform or structured Business Requirement Documents (BRD)
and generates a multi-step enterprise Automation Anywhere A360 bot plan
aiming for maximum executable automation (at least 50% baseline, up to 95%).
"""
import re
import unicodedata


def sanitize_bot_name(name):
    if not name:
        return "A360_Generated_Bot"
    # Normalize unicode
    name = unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode('ascii')
    # Replace spaces with underscores
    name = re.sub(r'\s+', '_', name.strip())
    # Strip any characters not allowed in Automation Anywhere bot names
    name = re.sub(r'[^A-Za-z0-9_-]', '', name)
    # Collapse consecutive separators
    name = re.sub(r'[_\-]+', '_', name).strip('_')
    if not name:
        name = "A360_Generated_Bot"
    return name[:80]


def extract_keywords(text):
    text_lower = text.lower()
    return {
        'excel': any(k in text_lower for k in ('excel', '.xlsx', '.xls', 'spreadsheet', 'workbook', 'sheets', 'worksheet')),
        'email': any(k in text_lower for k in ('email', 'mail', 'outlook', 'send email', 'notification', 'notify', 'stakeholder')),
        'file_copy': any(k in text_lower for k in ('copy file', 'move file', 'archive', 'backup', 'transfer file', 'save file', 'export file')),
        'file_delete': any(k in text_lower for k in ('delete file', 'remove file', 'clean file', 'clean temp', 'purge', 'delete temporary')),
        'folder': any(k in text_lower for k in ('folder', 'directory', 'create folder', 'create directory', 'path')),
        'loop': any(k in text_lower for k in ('loop', 'for each', 'iterate', 'every row', 'each row', 'each file', 'records', 'items', 'transactions')),
        'condition': any(k in text_lower for k in ('if ', 'condition', 'verify', 'validate', 'check if', 'does file exist', 'whether', 'ensure')),
        'database': any(k in text_lower for k in ('database', 'sql', 'query', 'table', 'db', 'oracle', 'postgres', 'select ', 'erp database')),
        'datetime': any(k in text_lower for k in ('date', 'time', 'timestamp', 'current date', 'format date')),
        'subtask': any(k in text_lower for k in ('subtask', 'sub-task', 'child bot', 'run task', 'master task', 'performer', 'dispatcher', 'module')),
        'screen_capture': any(k in text_lower for k in ('screen record', 'screen recording', 'record screen', 'screenshot', 'capture screen', 'screen capture', 'desktop capture', 'capture desktop')),
        'message': any(k in text_lower for k in ('message box', 'display message', 'show message', 'alert', 'prompt'))
    }


def parse_brd_into_structure(text, requested_name=None):
    """Parse BRD text into a structured enterprise bot specification with guaranteed full step capture."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        raise ValueError("Requirement document is empty.")

    # 1. Infer Process Title & Bot Name
    bot_name = None
    if requested_name and requested_name.strip():
        bot_name = sanitize_bot_name(requested_name)
    else:
        for line in lines[:8]:
            m = re.match(r'^(?:process\s*name|bot\s*name|title|subject)\s*[:=-]\s*(.+)$', line, re.I)
            if m:
                raw_name = m.group(1).strip()
                bot_name = sanitize_bot_name(raw_name)
                break
        if not bot_name:
            for line in lines[:6]:
                m = re.match(r'^(?:brd|objective|overview)\s*[:=-]\s*(.+)$', line, re.I)
                if m:
                    bot_name = sanitize_bot_name(m.group(1).strip())
                    break
        if not bot_name:
            first_line_clean = re.sub(r'^[#*\-0-9.\s]+', '', lines[0]).strip()
            bot_name = sanitize_bot_name(first_line_clean) if first_line_clean else "A360_Automated_Process"

    kw = extract_keywords(text)

    # 2. Extract potential email addresses, file paths, or specific parameters
    email_matches = re.findall(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+', text)
    target_email = email_matches[0] if email_matches else "process.owner@hp.com"

    path_matches = re.findall(r'(?:[A-Za-z]:\\[^"\'\r\n<>|:*?]+|\\\\[^"\'\r\n<>|:*?]+)', text)
    input_path = path_matches[0] if len(path_matches) > 0 else r"C:\Automation\Input"
    output_path = path_matches[1] if len(path_matches) > 1 else r"C:\Automation\Output"

    # 3. Detect Steps from BRD structure (Supports Markdown headings, bulleted steps, numbered lines, phases, activities)
    detected_steps = []
    current_step = None

    # Ultra-robust step pattern matching:
    # 1. "Step 1: ...", "Step 1 - ...", "STEP 01: ...", "Phase 1: ...", "Stage 1: ...", "Task 1: ...", "Activity 1: ..."
    # 2. Bulleted or hashed steps: "- Step 1: ...", "* Step 1: ...", "## Step 1: ...", "### 1. ..."
    # 3. Numbered lists: "1. ...", "1) ...", "1 - ...", "1: ...", "1.1 ...", "(1) ...", "[1] ..."
    # 4. Standalone Markdown subheadings: "## Ingestion", "### Data Processing"
    step_pattern = re.compile(
        r'^[\s#*\-•+~]*'
        r'(?:'
        r'(?:step|phase|stage|task|activity|action|part|section)\s*[:.-]?\s*\d+[a-zA-Z]?[:.-]?'
        r'|'
        r'(?:step|phase|stage|task)\s+[a-zA-Z][:.-]?'
        r'|'
        r'\d+(?:\.\d+)*(?:[\.\)\:\-]|(?=\s+[A-Za-z]))'
        r'|'
        r'\(\d+\)|\[\d+\]'
        r'|'
        r'#{2,4}\s*(?:step|\d+)?'
        r')\s*[:.-]?\s*(.+)$',
        re.I
    )

    # Keywords that indicate metadata rather than an executable process step
    skip_header_pattern = re.compile(r'^(?:process\s*name|objective|overview|summary|description|scope|author|date|version)\s*[:=-]', re.I)

    for line in lines:
        if skip_header_pattern.match(line):
            continue

        m = step_pattern.match(line)
        if m:
            raw_title = m.group(1).strip()
            # Clean leading punctuation or artifacts
            cleaned_title = re.sub(r'^[:.\-\s*#•]+', '', raw_title).strip()
            # Clean duplicate "Step X" prefix if user wrote "Step 1: Step 1 Ingestion"
            cleaned_title = re.sub(r'^(?:step|phase|stage|task)\s*\d+[:.-]?\s*', '', cleaned_title, flags=re.I).strip()
            if not cleaned_title:
                cleaned_title = f"Process Execution Phase {len(detected_steps) + 1}"

            if current_step:
                detected_steps.append(current_step)
            current_step = {'title': cleaned_title, 'details': []}
        elif current_step is not None:
            # Sub-bullet or description line under the current step
            clean_detail = re.sub(r'^[-*#•+~>\s]+', '', line).strip()
            if clean_detail:
                current_step['details'].append(clean_detail)

    if current_step:
        detected_steps.append(current_step)

    # Fallback 1: If no structured step prefixes were found, look for bulleted action lines
    if not detected_steps:
        for line in lines:
            if skip_header_pattern.match(line):
                continue
            if line.startswith(('-', '*', '•', '+', '~')) and len(line) > 3:
                clean_bullet = re.sub(r'^[-*•+~\s]+', '', line).strip()
                if clean_bullet and not clean_bullet.lower().startswith(('overview', 'prerequisites', 'note')):
                    detected_steps.append({
                        'title': clean_bullet,
                        'details': [clean_bullet]
                    })

    # Fallback 2: Paragraph-based splitting if text is narrative
    if not detected_steps:
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
        for p in paragraphs:
            if skip_header_pattern.match(p):
                continue
            plines = [l.strip() for l in p.splitlines() if l.strip()]
            if plines:
                head = re.sub(r'^[-*#•+\s]+', '', plines[0]).strip()
                tails = [re.sub(r'^[-*#•+\s]+', '', l).strip() for l in plines[1:]]
                if head and not head.lower().startswith(('process name', 'overview', 'author')):
                    detected_steps.append({
                        'title': head[:80],
                        'details': tails if tails else [head]
                    })

    # Fallback 3: Standard enterprise phased baseline if BRD had zero extractable lines
    if not detected_steps:
        detected_steps = [
            {
                'title': 'Initialization & Setup',
                'details': ['Read configuration dictionary and establish run parameters',
                            'Initialize working directories and log bot start']
            },
            {
                'title': 'Input Validation & Verification',
                'details': ['Verify input files and directories exist before processing',
                            'Stage input files to processing folder']
            },
            {
                'title': 'Core Business Logic Execution',
                'details': ['Process transactions and record status',
                            'Handle business rules and intermediate data manipulation']
            },
            {
                'title': 'Reporting & Notification',
                'details': ['Generate processing summary report and notify stakeholders',
                            'Clean up temporary session resources']
            }
        ]

    # 4. Synthesize Enterprise Variables
    variables = [
        {'name': 'sErrorMessage', 'type': 'STRING', 'input': False, 'output': True, 'desc': 'Error message caught during execution'},
        {'name': 'nErrorLineNumber', 'type': 'NUMBER', 'input': False, 'output': True, 'desc': 'Line number where exception occurred'},
        {'name': 'sBotStatus', 'type': 'STRING', 'input': False, 'output': True, 'desc': 'Final execution status: SUCCESS, FAILED, WARNING'},
        {'name': 'sBotComments', 'type': 'STRING', 'input': False, 'output': True, 'desc': 'Audit remarks and processing comments'},
        {'name': 'dictConfig', 'type': 'DICTIONARY', 'input': True, 'output': False, 'desc': 'Process configuration parameters'},
        {'name': 'sProcessName', 'type': 'STRING', 'input': False, 'output': False, 'desc': 'Process name for logging and auditing', 'default': bot_name},
        {'name': 'sInputFolderPath', 'type': 'STRING', 'input': False, 'output': False, 'desc': 'Source data directory', 'default': input_path},
        {'name': 'sOutputFolderPath', 'type': 'STRING', 'input': False, 'output': False, 'desc': 'Destination output/archive directory', 'default': output_path},
        {'name': 'sCurrentDate', 'type': 'STRING', 'input': False, 'output': False, 'desc': 'Formatted execution timestamp'}
    ]

    if kw['excel'] or kw['loop']:
        variables.extend([
            {'name': 'sExcelFilePath', 'type': 'STRING', 'input': False, 'output': False, 'desc': 'Primary Excel workbook path', 'default': rf'{input_path}\Data.xlsx'},
            {'name': 'sExcelSession', 'type': 'SESSION', 'input': False, 'output': False, 'desc': 'Active Excel MS session'},
            {'name': 'tTransactionData', 'type': 'TABLE', 'input': False, 'output': False, 'desc': 'Transactions extracted from Excel or DB'},
            {'name': 'rCurrentRow', 'type': 'RECORD', 'input': False, 'output': False, 'desc': 'Current iteration data row'},
            {'name': 'nTotalRows', 'type': 'NUMBER', 'input': False, 'output': False, 'desc': 'Total transactions count'}
        ])

    if kw['database']:
        variables.extend([
            {'name': 'sDbConnectionString', 'type': 'STRING', 'input': True, 'output': False, 'desc': 'Database connection URL or connection string', 'default': 'Server=myServerAddress;Database=myDataBase;Uid=myUsername;Pwd=myPassword;'},
            {'name': 'sSqlDbSession', 'type': 'SESSION', 'input': False, 'output': False, 'desc': 'Active database connection session'},
            {'name': 'tTableData', 'type': 'TABLE', 'input': False, 'output': False, 'desc': 'Data extracted from SQL database'}
        ])

    if kw['email']:
        variables.extend([
            {'name': 'sEmailRecipient', 'type': 'STRING', 'input': False, 'output': False, 'desc': 'Primary notification recipient', 'default': target_email},
            {'name': 'sEmailSubject', 'type': 'STRING', 'input': False, 'output': False, 'desc': 'Notification email subject', 'default': f'[{bot_name}] Automation Execution Completed'},
            {'name': 'sEmailBody', 'type': 'STRING', 'input': False, 'output': False, 'desc': 'Notification email HTML body', 'default': '<p>Process execution finished successfully.</p>'}
        ])

    if kw['subtask']:
        variables.extend([
            {'name': 'dSubTaskInputs', 'type': 'DICTIONARY', 'input': False, 'output': False, 'desc': 'Input parameters for child task'},
            {'name': 'dSubTaskOutputs', 'type': 'DICTIONARY', 'input': False, 'output': False, 'desc': 'Output parameters returned by child task'}
        ])

    if kw.get('screen_capture'):
        variables.extend([
            {'name': 'sScreenshotPath', 'type': 'STRING', 'input': False, 'output': False, 'desc': 'Path where screen capture or recording image is stored', 'default': rf'{output_path}\ScreenCapture.png'}
        ])

    # 5. Build Action Plan for each step (With detailed actions mapping to requirements)
    synthesized_steps = []
    total_actions_count = 0
    step_num = 1

    for raw_step in detected_steps:
        stitle = raw_step['title']
        details = raw_step.get('details', [])
        sdesc = " | ".join(details) if details else stitle
        actions = []

        # Comment & Logger for standard traceability
        actions.append({
            'type': 'comment',
            'package': 'Comment',
            'name': 'Step Marker',
            'text': f"--- Step {step_num}: {stitle} ---",
            'detail': f"Section header: {stitle}"
        })

        actions.append({
            'type': 'logger',
            'package': 'Logger',
            'name': 'Log Start',
            'log_type': 'INFO',
            'message': f"Starting Step {step_num}: {stitle}",
            'detail': f"Log execution start for Step {step_num}"
        })

        content_lower = (stitle + " " + sdesc).lower()

        # Step 1 / Initialization logic
        if any(w in content_lower for w in ('init', 'config', 'setup', 'start', 'load', 'prepare')):
            actions.append({
                'type': 'datetime_format',
                'package': 'Datetime',
                'name': 'Format Date',
                'pattern': 'yyyy-MM-dd HH:mm:ss',
                'target_var': 'sCurrentDate',
                'detail': 'Format current execution timestamp into $sCurrentDate$'
            })
            actions.append({
                'type': 'string_assign',
                'package': 'String',
                'name': 'Set Status',
                'source': 'IN_PROGRESS',
                'target': 'sBotStatus',
                'detail': "Set $sBotStatus$ = 'IN_PROGRESS'"
            })
            actions.append({
                'type': 'folder_create',
                'package': 'Folder',
                'name': 'Create Folder',
                'path': '$sOutputFolderPath$',
                'overwrite': False,
                'detail': 'Ensure destination output directory exists'
            })

        # Database connections & queries
        if any(w in content_lower for w in ('database', 'sql', 'query', 'db', 'oracle', 'postgres', 'tabledata')):
            actions.append({
                'type': 'db_connect',
                'package': 'Database',
                'name': 'Connect DB',
                'connection_url': '$sDbConnectionString$',
                'session_var': 'sSqlDbSession',
                'detail': 'Connect to ERP database session $sSqlDbSession$'
            })
            actions.append({
                'type': 'db_query',
                'package': 'Database',
                'name': 'Export to Table',
                'query_sql': 'SELECT * FROM ProcessTransactions WHERE Status = 0',
                'session_var': 'sSqlDbSession',
                'target_table_var': 'tTableData',
                'detail': 'Query pending transactions into DataTable $tTableData$'
            })
            actions.append({
                'type': 'table_row_count',
                'package': 'DataTable',
                'name': 'Row Count',
                'table_var': 'tTableData',
                'target_var': 'nTotalRows',
                'detail': 'Count rows in $tTableData$ into $nTotalRows$'
            })

        # Validation & File checks
        if any(w in content_lower for w in ('check', 'validate', 'verify', 'exist', 'file exist', 'prerequisite')):
            actions.append({
                'type': 'if_file_exists',
                'package': 'If / File',
                'name': 'File Exists Condition',
                'path': '$sExcelFilePath$' if kw['excel'] else '$sInputFolderPath$\\input.txt',
                'desc': 'Verify required input file exists before continuing',
                'detail': 'Check if prerequisite file exists'
            })

        # File copying & Archival
        if any(w in content_lower for w in ('copy', 'archive', 'move', 'backup', 'transfer', 'stage')):
            actions.append({
                'type': 'file_copy',
                'package': 'File',
                'name': 'Copy Files',
                'source': '$sInputFolderPath$\\*.*',
                'destination': '$sOutputFolderPath$',
                'overwrite': False,
                'detail': 'Copy files to destination folder $sOutputFolderPath$'
            })

        # File deletion & Cleanup
        if any(w in content_lower for w in ('delete', 'remove', 'clean', 'purge', 'temp')):
            actions.append({
                'type': 'file_delete',
                'package': 'File',
                'name': 'Delete Files',
                'path': '$sInputFolderPath$\\*.tmp',
                'detail': 'Clean temporary session files'
            })

        # Excel operations
        if any(w in content_lower for w in ('excel', 'spreadsheet', 'workbook', 'read data', 'sheet')):
            actions.append({
                'type': 'excel_open',
                'package': 'Excel MS',
                'name': 'Open Spreadsheet',
                'path': '$sExcelFilePath$',
                'session': 'Default',
                'contains_header': True,
                'detail': 'Open workbook $sExcelFilePath$ (Session: Default)'
            })
            actions.append({
                'type': 'excel_close',
                'package': 'Excel MS',
                'name': 'Close Spreadsheet',
                'session': 'Default',
                'is_save': False,
                'detail': 'Close Excel workbook session'
            })

        # Loop logic: Table loop or File loop
        if any(w in content_lower for w in ('loop', 'for each', 'iterate', 'process rows', 'transactions', 'items', 'records')):
            if any(w in content_lower for w in ('file', 'folder', 'files')):
                actions.append({
                    'type': 'loop_files',
                    'package': 'Loop / File',
                    'name': 'Iterate Files',
                    'folder_path': '$sInputFolderPath$',
                    'file_dict_var': 'dFilesInFolder',
                    'detail': 'For each file in $sInputFolderPath$ into $dFilesInFolder$'
                })
            else:
                actions.append({
                    'type': 'loop_datatable',
                    'package': 'Loop / Table',
                    'name': 'Iterate Rows',
                    'table_var': 'tTransactionData',
                    'record_var': 'rCurrentRow',
                    'detail': 'For each row in $tTransactionData$ into $rCurrentRow$'
                })

        # Screen Recording / Screen Capture
        if any(w in content_lower for w in ('screen record', 'screen recording', 'record screen', 'screenshot', 'capture screen', 'screen capture', 'desktop capture')):
            actions.append({
                'type': 'screen_capture',
                'package': 'Screen',
                'name': 'Capture Desktop',
                'path': '$sScreenshotPath$',
                'overwrite': True,
                'detail': 'Capture desktop screen recording / screenshot into $sScreenshotPath$'
            })

        # Subtask orchestration
        if any(w in content_lower for w in ('subtask', 'child', 'run task', 'delegate', 'performer', 'dispatcher', 'module')):
            actions.append({
                'type': 'subtask_call',
                'package': 'TaskBot',
                'name': 'Run TaskBot',
                'bot_path': r'Automation Anywhere\Bots\Reusable\SubTasks\ProcessItem',
                'inputs': {'sInputFolder': '$sInputFolderPath$'},
                'outputs': {'sErrorMessage': 'sErrorMessage'},
                'detail': r'Execute child bot: Reusable\SubTasks\ProcessItem'
            })

        # Email & Final Status Notification
        if any(w in content_lower for w in ('email', 'notify', 'notification', 'mail', 'report', 'complete', 'finish', 'summary')):
            actions.append({
                'type': 'string_assign',
                'package': 'String',
                'name': 'Set Status SUCCESS',
                'source': 'SUCCESS',
                'target': 'sBotStatus',
                'detail': "Set $sBotStatus$ = 'SUCCESS'"
            })
            actions.append({
                'type': 'email_send',
                'package': 'Email',
                'name': 'Send Notification',
                'to': '$sEmailRecipient$',
                'subject': '$sEmailSubject$',
                'body': '$sEmailBody$',
                'detail': 'Send summary email notification to $sEmailRecipient$'
            })

        if any(w in content_lower for w in ('message', 'alert', 'display', 'show message', 'prompt')):
            actions.append({
                'type': 'message_box',
                'package': 'MessageBox',
                'name': 'Message Box',
                'title': f'{bot_name} Alert',
                'message': f'{stitle} completed successfully.',
                'detail': f'Display completion alert for {stitle}'
            })

        # If no domain action was triggered for this step (e.g. portal login, API, custom business rule),
        # create a structured subtask / action node so the step is NEVER empty!
        functional_actions = [a for a in actions if a['type'] not in ('comment', 'logger')]
        if not functional_actions:
            subtask_clean_name = sanitize_bot_name(stitle)[:30]
            actions.append({
                'type': 'subtask_call',
                'package': 'TaskBot',
                'name': 'Run Modular SubTask',
                'bot_path': rf'Automation Anywhere\Bots\Reusable\Modules\{subtask_clean_name}',
                'inputs': {'sProcessName': '$sProcessName$'},
                'outputs': {'sErrorMessage': 'sErrorMessage'},
                'detail': f'Execute specialized modular sub-bot for: {stitle}'
            })

        step_slug = sanitize_bot_name(stitle)
        subtask_name = f"ST_{step_num:02d}_{step_slug}"
        subtask_path = f"Automation Anywhere\\Bots\\{bot_name}\\Tasks\\SubTasks\\{subtask_name}"

        synthesized_steps.append({
            'step_number': step_num,
            'title': f"Step {step_num}: {stitle}",
            'raw_title': stitle,
            'subtask_name': subtask_name,
            'subtask_path': subtask_path,
            'description': sdesc,
            'details': details,
            'actions': actions
        })
        total_actions_count += len(actions)
        step_num += 1

    # 6. Child Bots Catalog for Enterprise Modularization
    child_bots = []
    for s in synthesized_steps:
        child_bots.append({
            'step_number': s['step_number'],
            'name': s['subtask_name'],
            'path': s['subtask_path'],
            'title': s['title'],
            'raw_title': s['raw_title'],
            'description': s['description'],
            'actions_count': len(s['actions'])
        })

    # 7. Dynamic Coverage Percentage Calculation
    # Baseline framework is 50%. With rich actionable mappings, it scales from 70% to 95%!
    coverage = min(95, max(50, 50 + total_actions_count * 2))

    questions = [
        "What specific Control Room credentials / Credential Vault lockers should be mapped for secure access?",
        "Are there specific business exception thresholds or rejection rules to flag before processing?",
    ]
    if kw['database']:
        questions.append("What is the exact database server address and SQL table schema to query?")
    if kw['excel']:
        questions.append("What is the exact sheet name and column header mapping expected in the input Excel workbook?")
    if kw['email']:
        questions.append(f"Is {target_email} the designated production distribution list or should CC/BCC stakeholders be added?")

    assumptions = [
        "Process will run in unattended or desktop mode with standard Windows filesystem permissions.",
        "Input paths and directory structures conform to the enterprise standard layout.",
        "Standard Automation Anywhere ErrorHandler will catch BotException and write error status to sErrorMessage.",
        "Sub-task dependencies and Control Room packages will be available in the target Control Room environment."
    ]

    return {
        'bot_name': bot_name,
        'summary': f"Enterprise Automation 360 Bot Structure for '{bot_name}' synthesized from BRD.",
        'category': 'Finance' if any(w in text.lower() for w in ('finance', 'invoice', 'rebate', 'tax', 'accounting', 'cost')) else 'Operations',
        'keywords': kw,
        'variables': variables,
        'steps': synthesized_steps,
        'child_bots': child_bots,
        'total_steps': len(synthesized_steps),
        'total_actions': total_actions_count,
        'questions': questions,
        'assumptions': assumptions,
        'coverage_percentage': coverage,
        'ready_for_generation': True
    }
