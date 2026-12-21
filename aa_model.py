"""Automation Anywhere A360 Action and AST Knowledge Model.
Derived from real Automation 360 Control Room packages and exports.
"""
import copy
import uuid

# Package registry mapping package name to default validated version and jar filename
PACKAGE_REGISTRY = {
    'Comment': {
        'name': 'Comment',
        'version': '2.17.0',
        'jar': 'bot-command-comment-2.17.0.jar',
        'settingsAttributes': []
    },
    'Step': {
        'name': 'Step',
        'version': '2.6.0',
        'jar': 'bot-command-step-2.6.0.jar',
        'settingsAttributes': []
    },
    'ErrorHandler': {
        'name': 'ErrorHandler',
        'version': '2.13.0-20241115-120032',
        'jar': 'bot-command-error-handler-2.13.0-20241115-120032.jar',
        'settingsAttributes': []
    },
    'Logger': {
        'name': 'Logger',
        'version': '1.1.0-20230124-104548',
        'jar': 'Logger-1.1.0-20230124-104548.jar',
        'settingsAttributes': []
    },
    'String': {
        'name': 'String',
        'version': '5.11.3',
        'jar': 'bot-command-string-5.11.3.jar',
        'settingsAttributes': []
    },
    'Dictionary': {
        'name': 'Dictionary',
        'version': '3.14.0',
        'jar': 'bot-command-dictionary-3.14.0.jar',
        'settingsAttributes': []
    },
    'If': {
        'name': 'If',
        'version': '3.7.14-20231116-000453',
        'jar': 'bot-command-if-3.7.14-20231116-000453.jar',
        'settingsAttributes': []
    },
    'Loop': {
        'name': 'Loop',
        'version': '3.8.1-20231117-175130',
        'jar': 'bot-command-loop-3.8.1-20231117-175130.jar',
        'settingsAttributes': []
    },
    'File': {
        'name': 'File',
        'version': '6.11.0',
        'jar': 'bot-command-file-6.11.0.jar',
        'settingsAttributes': []
    },
    'Folder': {
        'name': 'Folder',
        'version': '6.12.1',
        'jar': 'bot-command-folder-6.12.1.jar',
        'settingsAttributes': []
    },
    'Email': {
        'name': 'Email',
        'version': '3.33.5',
        'jar': 'bot-command-email-3.33.5.jar',
        'settingsAttributes': []
    },
    'Excel_MS': {
        'name': 'Excel_MS',
        'version': '6.21.7',
        'jar': 'bot-command-msexcel-6.21.7.jar',
        'settingsAttributes': []
    },
    'TaskBot': {
        'name': 'TaskBot',
        'version': '2.8.0-20230530-152744',
        'jar': 'bot-command-task-2.8.0-20230530-152744.jar',
        'settingsAttributes': []
    },
    'MessageBox': {
        'name': 'MessageBox',
        'version': '3.8.1',
        'jar': 'bot-command-messagebox-3.8.1.jar',
        'settingsAttributes': []
    },
    'DataTable': {
        'name': 'DataTable',
        'version': '4.12.1',
        'jar': 'bot-command-table-4.12.1.jar',
        'settingsAttributes': []
    },
    'Database': {
        'name': 'Database',
        'version': '5.4.0',
        'jar': 'bot-command-database-5.4.0.jar',
        'settingsAttributes': []
    },
    'Record': {
        'name': 'Record',
        'version': '1.10.0',
        'jar': 'bot-command-record-1.10.0.jar',
        'settingsAttributes': []
    },
    'List': {
        'name': 'List',
        'version': '2.13.0',
        'jar': 'bot-command-list-2.13.0.jar',
        'settingsAttributes': []
    },
    'Datetime': {
        'name': 'Datetime',
        'version': '2.16.1',
        'jar': 'bot-command-datetime-2.16.1.jar',
        'settingsAttributes': []
    },
    'Number': {
        'name': 'Number',
        'version': '3.9.1',
        'jar': 'bot-command-number-3.9.1.jar',
        'settingsAttributes': []
    },
    'Boolean': {
        'name': 'Boolean',
        'version': '2.11.0',
        'jar': 'bot-command-boolean-2.11.0.jar',
        'settingsAttributes': []
    },
    'Screen': {
        'name': 'Screen',
        'version': '2.4.0-20211011-142133',
        'jar': 'bot-command-screen-2.4.0-20211011-142133.jar',
        'settingsAttributes': []
    }
}

DEFAULT_PROPERTIES = {
    'botCodeVersion': '1',
    'improvedNumberSupport': False,
    'timeout': '0s',
    'automationPriority': 'PRIORITY_MEDIUM',
    'runInChildWindow': False,
    'runInChildWindowMode': 'DESKTOP'
}


def new_uid():
    return str(uuid.uuid4())


def create_variable(name, var_type='STRING', input=False, output=False, description='', default_val=None):
    """Create an AA A360 variable descriptor."""
    v = {
        'name': name,
        'description': description,
        'type': var_type,
        'readOnly': False,
        'input': input,
        'output': output
    }
    if default_val is not None:
        v['defaultValue'] = default_val
    else:
        if var_type == 'STRING':
            v['defaultValue'] = {'type': 'STRING', 'string': ''}
        elif var_type == 'NUMBER':
            v['defaultValue'] = {'type': 'NUMBER', 'number': '0'}
        elif var_type == 'BOOLEAN':
            v['defaultValue'] = {'type': 'BOOLEAN', 'boolean': False}
        elif var_type in ('DICTIONARY', 'LIST', 'TABLE', 'SESSION', 'RECORD', 'DATETIME'):
            # These typically default to null or unassigned in A360
            v['defaultValue'] = None
    return v


def create_comment(text):
    return {
        'uid': new_uid(),
        'commandName': 'Comment',
        'packageName': 'Comment',
        'disabled': false if False else False,
        'attributes': [
            {
                'name': 'comment',
                'value': {
                    'type': 'STRING',
                    'string': text
                }
            }
        ]
    }


def create_step(title, children=None):
    return {
        'uid': new_uid(),
        'commandName': 'step',
        'packageName': 'Step',
        'disabled': False,
        'attributes': [
            {
                'name': 'title',
                'value': {
                    'type': 'STRING',
                    'string': title
                }
            }
        ],
        'children': children or []
    }


def create_try_catch(try_children, catch_children=None, error_msg_var='sErrorMessage', error_line_var='nErrorLineNumber'):
    catch_node = {
        'uid': new_uid(),
        'commandName': 'catch',
        'packageName': 'ErrorHandler',
        'disabled': False,
        'attributes': [
            {
                'name': 'exceptionType',
                'value': {
                    'type': 'EXCEPTION',
                    'exceptionName': 'BotException',
                    'packageName': 'ErrorHandler'
                }
            }
        ],
        'returns': {
            'errorMessage': {
                'type': 'VARIABLE',
                'variableName': error_msg_var
            },
            'errorLineNumber': {
                'type': 'VARIABLE',
                'variableName': error_line_var
            }
        },
        'children': catch_children or []
    }
    return {
        'uid': new_uid(),
        'commandName': 'try',
        'packageName': 'ErrorHandler',
        'disabled': False,
        'children': try_children or [],
        'branches': [catch_node]
    }


def create_logger(log_type, message, reference=''):
    is_expr = message.startswith('$') and message.endswith('$')
    val = {'type': 'STRING', 'expression': message} if is_expr else {'type': 'STRING', 'string': message}
    return {
        'uid': new_uid(),
        'commandName': 'log',
        'packageName': 'Logger',
        'disabled': False,
        'attributes': [
            {'name': 'logType', 'value': {'type': 'STRING', 'string': log_type}},
            {'name': 'logMessage', 'value': val},
            {'name': 'reference', 'value': {'type': 'STRING', 'string': reference}}
        ]
    }


def create_string_assign(source_val, target_var):
    is_expr = source_val.startswith('$') and source_val.endswith('$')
    val = {'type': 'STRING', 'expression': source_val} if is_expr else {'type': 'STRING', 'string': source_val}
    return {
        'uid': new_uid(),
        'commandName': 'assign',
        'packageName': 'String',
        'disabled': False,
        'attributes': [
            {'name': 'sourceString', 'value': val}
        ],
        'returnTo': {
            'type': 'VARIABLE',
            'variableName': target_var
        }
    }


def create_string_replace(source_var, find_str, replace_with, target_var):
    return {
        'uid': new_uid(),
        'commandName': 'replace',
        'packageName': 'String',
        'disabled': False,
        'attributes': [
            {'name': 'sourceString', 'value': {'type': 'STRING', 'expression': f'${source_var}$'}},
            {'name': 'find', 'value': {'type': 'STRING', 'string': find_str}},
            {'name': 'isCaseSensitive', 'value': {'type': 'BOOLEAN', 'boolean': False}},
            {'name': 'isRegularExpression', 'value': {'type': 'BOOLEAN', 'boolean': False}},
            {'name': 'startIndex', 'value': {'type': 'NUMBER', 'number': '1'}},
            {'name': 'count', 'value': {'type': 'NUMBER', 'number': '0'}},
            {'name': 'replaceWith', 'value': {'type': 'STRING', 'string': replace_with}}
        ],
        'returnTo': {
            'type': 'VARIABLE',
            'variableName': target_var
        }
    }


def create_dict_get(source_dict_var, key_name, target_var):
    return {
        'uid': new_uid(),
        'commandName': 'get',
        'packageName': 'Dictionary',
        'disabled': False,
        'attributes': [
            {'name': 'sourceMap', 'value': {'type': 'VARIABLE', 'variableName': source_dict_var}},
            {'name': 'key', 'value': {'type': 'STRING', 'string': key_name}}
        ],
        'returnTo': {
            'type': 'VARIABLE',
            'variableName': target_var
        }
    }


def create_folder(folder_path, is_overwrite=False):
    is_expr = '$' in folder_path
    val = {'type': 'STRING', 'expression': folder_path} if is_expr else {'type': 'STRING', 'string': folder_path}
    return {
        'uid': new_uid(),
        'commandName': 'createFolder',
        'packageName': 'Folder',
        'disabled': False,
        'attributes': [
            {'name': 'folderPath', 'value': val},
            {'name': 'isOverwrite', 'value': {'type': 'BOOLEAN', 'boolean': is_overwrite}}
        ]
    }


def create_file_copy(source_path, dest_path, is_overwrite=False):
    src_expr = 'file://' + (source_path if source_path.startswith('$') else source_path)
    val_src = {'type': 'FILE', 'expression': src_expr} if '$' in src_expr else {'type': 'FILE', 'string': src_expr}
    val_dst = {'type': 'STRING', 'expression': dest_path} if '$' in dest_path else {'type': 'STRING', 'string': dest_path}
    return {
        'uid': new_uid(),
        'commandName': 'copyFiles',
        'packageName': 'File',
        'disabled': False,
        'attributes': [
            {'name': 'sourceFilePath', 'value': val_src},
            {'name': 'destinationPath', 'value': val_dst},
            {'name': 'isOverwrite', 'value': {'type': 'BOOLEAN', 'boolean': is_overwrite}},
            {'name': 'isParallel', 'value': {'type': 'BOOLEAN', 'boolean': False}},
            {'name': 'isSize', 'value': {'type': 'BOOLEAN', 'boolean': False}},
            {'name': 'isDate', 'value': {'type': 'BOOLEAN', 'boolean': False}}
        ]
    }


def create_excel_open(file_path, session_name='Default', contains_header=True):
    is_expr = '$' in file_path
    path_val = {'type': 'FILE', 'expression': f'file://{file_path}'} if is_expr else {'type': 'FILE', 'string': f'file://{file_path}'}
    return {
        'uid': new_uid(),
        'commandName': 'OpenSpreadsheet',
        'packageName': 'Excel_MS',
        'disabled': False,
        'attributes': [
            {'name': 'excelSourceOption', 'value': {'type': 'STRING', 'string': 'desktopfilepath'}},
            {'name': 'filePath', 'value': path_val},
            {'name': 'containsHeader', 'value': {'type': 'BOOLEAN', 'boolean': contains_header}},
            {'name': 'isSpecificSheet', 'value': {'type': 'BOOLEAN', 'boolean': False}},
            {'name': 'fileAccessMode', 'value': {'type': 'STRING', 'string': 'EDIT'}},
            {'name': 'isSecure', 'value': {'type': 'BOOLEAN', 'boolean': False}},
            {'name': 'loadAddIns', 'value': {'type': 'BOOLEAN', 'boolean': False}},
            {'name': 'excludeHiddenSheets', 'value': {'type': 'BOOLEAN', 'boolean': False}},
            {'name': 'containsChart', 'value': {'type': 'BOOLEAN', 'boolean': False}}
        ],
        'returnTo': {
            'type': 'SESSION',
            'sessionName': {'type': 'STRING', 'string': session_name},
            'sessionTarget': 'LOCAL'
        }
    }


def create_excel_close(session_name='Default', is_save=True):
    return {
        'uid': new_uid(),
        'commandName': 'CloseSpreadsheet',
        'packageName': 'Excel_MS',
        'disabled': False,
        'attributes': [
            {'name': 'isSave', 'value': {'type': 'BOOLEAN', 'boolean': is_save}},
            {'name': 'session', 'value': {'type': 'SESSION', 'sessionName': {'type': 'STRING', 'string': session_name}, 'sessionTarget': 'LOCAL'}}
        ]
    }


def create_email(to_addr, subject, body, attachment_path=''):
    val_to = {'type': 'STRING', 'expression': to_addr} if '$' in to_addr else {'type': 'STRING', 'string': to_addr}
    val_sub = {'type': 'STRING', 'expression': subject} if '$' in subject else {'type': 'STRING', 'string': subject}
    val_body = {'type': 'STRING', 'expression': body} if '$' in body else {'type': 'STRING', 'string': body}
    val_att = {'type': 'FILE', 'expression': f'file://{attachment_path}'} if '$' in attachment_path else {'type': 'FILE', 'string': f'file://{attachment_path}'} if attachment_path else {'type': 'FILE', 'string': ''}
    return {
        'uid': new_uid(),
        'commandName': 'sendMail',
        'packageName': 'Email',
        'disabled': False,
        'attributes': [
            {'name': 'toAddress', 'value': val_to},
            {'name': 'cc', 'value': {'type': 'STRING', 'string': ''}},
            {'name': 'bcc', 'value': {'type': 'STRING', 'string': ''}},
            {'name': 'subject', 'value': val_sub},
            {'name': 'attachmentsFilePath', 'value': val_att},
            {'name': 'ensureAttachmentsExist', 'value': {'type': 'BOOLEAN', 'boolean': False}},
            {'name': 'bodyFormat', 'value': {'type': 'STRING', 'string': 'HTML'}},
            {'name': 'message', 'value': val_body},
            {'name': 'goGreen', 'value': {'type': 'BOOLEAN', 'boolean': False}},
            {'name': 'serverType', 'value': {'type': 'STRING', 'string': 'OUTLOOK'}}
        ]
    }


def create_message_box(title, message, timeout_seconds=10):
    val_msg = {'type': 'STRING', 'expression': message} if '$' in message else {'type': 'STRING', 'string': message}
    return {
        'uid': new_uid(),
        'commandName': 'messageBox',
        'packageName': 'MessageBox',
        'disabled': False,
        'attributes': [
            {'name': 'title', 'value': {'type': 'STRING', 'string': title}},
            {'name': 'content', 'value': val_msg},
            {'name': 'scrollLines', 'value': {'type': 'NUMBER', 'number': '30'}},
            {'name': 'closeMsgBox', 'value': {'type': 'BOOLEAN', 'boolean': True}},
            {'name': 'timeOut', 'value': {'type': 'NUMBER', 'number': str(timeout_seconds)}}
        ]
    }


def create_subtask_call(bot_path, input_dict=None, output_dict=None):
    """Create a TaskBot.runTask node to invoke a subtask."""
    inputs = []
    if input_dict:
        for k, v in input_dict.items():
            inputs.append({
                'key': k,
                'value': {'type': 'STRING', 'expression': f'${v}$'} if not v.startswith('$') else {'type': 'STRING', 'expression': v}
            })
    return_dict = []
    if output_dict:
        for k, v in output_dict.items():
            return_dict.append({
                'key': k,
                'value': {'type': 'VARIABLE', 'variableName': v}
            })
    node = {
        'uid': new_uid(),
        'commandName': 'runTask',
        'packageName': 'TaskBot',
        'disabled': False,
        'attributes': [
            {
                'name': 'taskbot',
                'value': {
                    'type': 'TASKBOT',
                    'taskbotInput': {
                        'type': 'DICTIONARY',
                        'dictionary': inputs
                    },
                    'taskbotFile': {
                        'type': 'FILE',
                        'string': f'repository:///{bot_path.replace("\\", "/")}'
                    }
                }
            },
            {'name': 'repeatOption', 'value': {'type': 'STRING', 'string': 'DO_NOT_REPEAT'}},
            {'name': 'delayNextRepetition', 'value': {'type': 'BOOLEAN', 'boolean': False}},
            {'name': 'continueOnError', 'value': {'type': 'BOOLEAN', 'boolean': False}}
        ]
    }
    if return_dict:
        node['returnTo'] = {
            'type': 'DICTIONARY',
            'dictionary': return_dict
        }
    return node


def create_if_file_exists(file_path, children, else_children=None):
    """Create an If.if fileExists check node."""
    val_file = {'type': 'FILE', 'expression': f'file://{file_path}'} if '$' in file_path else {'type': 'FILE', 'string': f'file://{file_path}'}
    node = {
        'uid': new_uid(),
        'commandName': 'if',
        'packageName': 'If',
        'disabled': False,
        'attributes': [
            {
                'name': 'condition',
                'value': {
                    'type': 'CONDITIONAL',
                    'conditionalName': 'fileExists',
                    'packageName': 'File'
                },
                'attributes': [
                    {'name': 'sourceFilePath', 'value': val_file},
                    {'name': 'waitTimeout', 'value': {'type': 'NUMBER', 'number': '0'}}
                ]
            }
        ],
        'children': children or []
    }
    if else_children:
        node['branches'] = [{
            'uid': new_uid(),
            'commandName': 'else',
            'packageName': 'If',
            'disabled': False,
            'children': else_children
        }]
    return node


def create_loop_times(times_count, children):
    return {
        'uid': new_uid(),
        'commandName': 'loop.commands.start',
        'packageName': 'Loop',
        'disabled': False,
        'attributes': [
            {'name': 'loopType', 'value': {'type': 'STRING', 'string': 'TIMES'}},
            {'name': 'times', 'value': {'type': 'NUMBER', 'number': str(times_count)}}
        ],
        'children': children or []
    }


def create_loop_datatable(table_var, record_var, children):
    return {
        'uid': new_uid(),
        'commandName': 'loop.commands.start',
        'packageName': 'Loop',
        'disabled': False,
        'attributes': [
            {'name': 'loopType', 'value': {'type': 'STRING', 'string': 'ITERATOR'}},
            {
                'name': 'iterator',
                'returnTo': {'type': 'VARIABLE', 'variableName': record_var},
                'attributes': [
                    {'name': 'sourceTable', 'value': {'type': 'VARIABLE', 'variableName': table_var}}
                ],
                'value': {
                    'type': 'ITERATOR',
                    'iteratorName': 'iteratorTableRow',
                    'packageName': 'DataTable'
                }
            }
        ],
        'children': children or []
    }


def create_loop_files(folder_path, file_dict_var, children):
    is_expr = '$' in folder_path
    val = {'type': 'STRING', 'expression': folder_path} if is_expr else {'type': 'STRING', 'string': folder_path}
    return {
        'uid': new_uid(),
        'commandName': 'loop.commands.start',
        'packageName': 'Loop',
        'disabled': False,
        'attributes': [
            {'name': 'loopType', 'value': {'type': 'STRING', 'string': 'ITERATOR'}},
            {
                'name': 'iterator',
                'returnTo': {'type': 'VARIABLE', 'variableName': file_dict_var},
                'attributes': [
                    {'name': 'folderPath', 'value': val}
                ],
                'value': {
                    'type': 'ITERATOR',
                    'iteratorName': 'loop.iterators.files',
                    'packageName': 'File'
                }
            }
        ],
        'children': children or []
    }


def create_database_export_to_table(query_sql, session_var, target_table_var):
    is_expr = '$' in query_sql
    q_val = {'type': 'STRING', 'expression': query_sql} if is_expr else {'type': 'STRING', 'string': query_sql}
    return {
        'uid': new_uid(),
        'commandName': 'exportToDataTable',
        'packageName': 'Database',
        'disabled': False,
        'attributes': [
            {'name': 'query', 'value': q_val},
            {'name': 'session', 'value': {'type': 'SESSION', 'expression': f'${session_var}$'}}
        ],
        'returnTo': {
            'type': 'VARIABLE',
            'variableName': target_table_var
        }
    }


def create_database_connect(connection_url, session_var='sSqlDbSession', connection_mode='DEFAULT'):
    is_expr = '$' in connection_url
    url_val = {'type': 'STRING', 'expression': connection_url} if is_expr else {'type': 'STRING', 'string': connection_url}
    return {
        'uid': new_uid(),
        'commandName': 'connect',
        'packageName': 'Database',
        'disabled': False,
        'attributes': [
            {'name': 'connectionMode', 'value': {'type': 'STRING', 'string': connection_mode}},
            {'name': 'connectionOption', 'value': {'type': 'STRING', 'string': 'text'}},
            {'name': 'connectionURL', 'value': url_val},
            {'name': 'credentialEntryList', 'value': {'type': 'LIST', 'list': []}},
            {'name': 'use64BitDriver', 'value': {'type': 'BOOLEAN', 'boolean': False}},
            {'name': 'isUserDefinedDriver', 'value': {'type': 'BOOLEAN', 'boolean': False}}
        ],
        'returnTo': {
            'type': 'VARIABLE',
            'variableName': session_var
        }
    }


def create_datetime_to_string(pattern='yyyy-MM-dd HH:mm:ss', target_var='sCurrentDate'):
    return {
        'uid': new_uid(),
        'commandName': 'toString',
        'packageName': 'Datetime',
        'disabled': False,
        'attributes': [
            {'name': 'source', 'value': {'type': 'DATETIME', 'expression': '$System:Date$'}},
            {'name': 'selectPattern', 'value': {'type': 'STRING', 'string': 'CUSTOM'}},
            {'name': 'patternInput', 'value': {'type': 'STRING', 'string': pattern}}
        ],
        'returnTo': {
            'type': 'VARIABLE',
            'variableName': target_var
        }
    }


def create_file_delete(file_path):
    is_expr = '$' in file_path
    val = {'type': 'FILE', 'expression': f'file://{file_path}'} if is_expr else {'type': 'FILE', 'string': f'file://{file_path}'}
    return {
        'uid': new_uid(),
        'commandName': 'deleteFiles',
        'packageName': 'File',
        'disabled': False,
        'attributes': [
            {'name': 'filePath', 'value': val},
            {'name': 'isParallelDelete', 'value': {'type': 'BOOLEAN', 'boolean': False}},
            {'name': 'isSize', 'value': {'type': 'BOOLEAN', 'boolean': False}},
            {'name': 'isDate', 'value': {'type': 'BOOLEAN', 'boolean': False}}
        ]
    }


def create_table_row_count(table_var, target_var='nTempResultTableSize'):
    return {
        'uid': new_uid(),
        'commandName': 'getNumberOfRows',
        'packageName': 'DataTable',
        'disabled': False,
        'attributes': [
            {'name': 'table', 'value': {'type': 'VARIABLE', 'variableName': table_var}},
            {'name': 'rowCountSelection', 'value': {'type': 'STRING', 'string': 'totalRowSelection'}}
        ],
        'returnTo': {
            'type': 'VARIABLE',
            'variableName': target_var
        }
    }


def create_screen_capture(file_path='$sScreenshotPath$', is_overwrite=True):
    path_expr = file_path if file_path.startswith('file://') else f'file://{file_path}'
    val = {'type': 'FILE', 'expression': path_expr} if '$' in path_expr else {'type': 'FILE', 'string': path_expr}
    return {
        'uid': new_uid(),
        'commandName': 'captureDesktop',
        'packageName': 'Screen',
        'disabled': False,
        'attributes': [
            {'name': 'filePath', 'value': val},
            {'name': 'isOverwriteFile', 'value': {'type': 'BOOLEAN', 'boolean': is_overwrite}}
        ]
    }


