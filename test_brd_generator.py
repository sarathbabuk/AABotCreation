import io
import json
import pathlib
import unittest
import zipfile

from brd_synthesizer import parse_brd_into_structure
from aa_generator import generate_bot_package, build_taskbot_ast
from aa_tool import validate_zip, local_path

SAMPLE_BRD = """
Process Name: Invoice_Reconciliation_Process
Description: Automate the reconciliation of vendor invoices against purchase orders.

Step 1: Initialize System and Read Config
- Load configuration parameters from dictConfig
- Create directory C:\\Automation\\Reconciliation\\Output
- Log execution start

Step 2: Validate Input Excel File
- Check if C:\\Automation\\Reconciliation\\Input\\Invoices.xlsx exists

Step 3: Process Line Items
- Open Excel spreadsheet Invoices.xlsx
- Loop through rows and validate each transaction
- Close Excel spreadsheet

Step 4: Dispatch SubTask for ERP Sync
- Run taskbot Reusable\\SubTasks\\ProcessItem with current invoice data

Step 5: Completion Notification
- Send confirmation email to finance-team@hp.com
"""

class TestBrdGenerator(unittest.TestCase):
    def setUp(self):
        self.exp_path = pathlib.Path(r'..\Exp1').resolve()
        if not self.exp_path.exists():
            self.exp_path = pathlib.Path(r'..\Exp1.zip').resolve()

    def test_brd_parsing(self):
        struct = parse_brd_into_structure(SAMPLE_BRD)
        self.assertEqual(struct['bot_name'], 'Invoice_Reconciliation_Process')
        self.assertEqual(len(struct['steps']), 5)
        self.assertGreater(len(struct['variables']), 10)
        self.assertTrue(struct['keywords']['excel'])
        self.assertTrue(struct['keywords']['email'])
        self.assertTrue(struct['keywords']['subtask'])
        self.assertIn('sErrorMessage', [v['name'] for v in struct['variables']])
        self.assertIn('sBotStatus', [v['name'] for v in struct['variables']])

    def test_taskbot_ast_generation(self):
        struct = parse_brd_into_structure(SAMPLE_BRD)
        bot_ast, pkgs, used_pkgs = build_taskbot_ast(struct)
        self.assertIn('Comment', used_pkgs)
        self.assertIn('Step', used_pkgs)
        self.assertIn('ErrorHandler', used_pkgs)
        self.assertIn('Excel_MS', used_pkgs)
        self.assertIn('Email', used_pkgs)
        self.assertIn('TaskBot', used_pkgs)

        # Root must have comments and top-level ErrorHandler.try
        nodes = bot_ast['nodes']
        self.assertTrue(any(n['commandName'] == 'try' and n['packageName'] == 'ErrorHandler' for n in nodes))
        try_node = next(n for n in nodes if n['commandName'] == 'try')
        # Inside try must be the 5 Step nodes
        self.assertEqual(len(try_node['children']), 5)
        for s in try_node['children']:
            self.assertEqual(s['packageName'], 'Step')
            self.assertEqual(s['commandName'], 'step')

    def test_package_zip_generation_and_validation(self):
        struct = parse_brd_into_structure(SAMPLE_BRD)
        buf = io.BytesIO()
        target = generate_bot_package(self.exp_path, struct, buf, modular=True)
        # Ensure target follows the exact bot name
        self.assertEqual(target, r"Automation Anywhere\Bots\Invoice_Reconciliation_Process\Invoice_Reconciliation_Process")
        buf.seek(0)
        errors = validate_zip(buf)
        self.assertEqual(errors, [], f"Package validation errors: {errors}")

        # Check inside modular zip
        buf.seek(0)
        with zipfile.ZipFile(buf) as z:
            m = json.loads(z.read('manifest.json'))
            # Master Orchestrator + 5 Modular Child Bots (SubTasks)
            self.assertEqual(len(m['files']), 6)
            master_entry = m['files'][0]
            self.assertEqual(len(master_entry['scannedDependencies']), 5)
            self.assertGreaterEqual(len(m['packages']), 5)
            # Verify jar files are in archive
            for p in m['packages']:
                self.assertIn(p['path'], z.namelist())
            # Verify child taskbots are inside archive
            for child_entry in m['files'][1:]:
                self.assertIn(child_entry['path'].replace('\\', '/'), z.namelist())

        # Also test non-modular single bot mode
        buf_single = io.BytesIO()
        generate_bot_package(self.exp_path, struct, buf_single, modular=False)
        buf_single.seek(0)
        with zipfile.ZipFile(buf_single) as z_single:
            m_single = json.loads(z_single.read('manifest.json'))
            self.assertEqual(len(m_single['files']), 1)


if __name__ == '__main__':
    unittest.main()
