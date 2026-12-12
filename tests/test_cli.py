import io
import tempfile
import unittest
from pathlib import Path

from click.testing import CliRunner

from kicadverilog import convert, main

NETLIST = """(export (version E)
 (design (source "original.kicad_sch"))
 (components (comp (ref U1) (value Gate)
   (libsource (lib Logic) (part Gate))
   (fields (field (name VerilogCode) "assign Y = A;")
           (field (name VerilogModulePort) "1"))))
 (libparts (libpart (lib Logic) (part Gate)
   (pins (pin (num 1) (name A) (type input))
         (pin (num 2) (name Y) (type output)))))
 (nets (net (code 1) (name signal) (node (ref U1) (pin 1)))))"""


class CliTests(unittest.TestCase):
    def test_conversion_and_stream_ownership(self):
        source, output = io.StringIO(NETLIST), io.StringIO()
        convert(source, output, "my-circuit")
        text = output.getvalue()
        self.assertIn("module my_circuit", text)
        self.assertIn("input signal", text)
        self.assertIn("U1 _U1(signal, 1'bz);", text)
        self.assertIn("assign Y = A;", text)
        self.assertFalse(source.closed)

    def test_cli_output_and_errors(self):
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.net"
            target = Path(directory) / "my-output.v"
            source.write_text(NETLIST)
            result = runner.invoke(main, ["-i", str(source), "-o", str(target)])
            self.assertEqual(result.exit_code, 0, result.output)
            self.assertIn("module my_output", target.read_text())
            result = runner.invoke(main, ["-i", str(source), "-m", "custom"])
            self.assertEqual(result.exit_code, 0, result.output)
            self.assertIn("module custom", result.stdout)
            result = runner.invoke(main, ["-i", str(source), "-o", str(source)])
            self.assertNotEqual(result.exit_code, 0)
            self.assertEqual(source.read_text(), NETLIST)
            source.write_text("invalid")
            previous = target.read_text()
            result = runner.invoke(main, ["-i", str(source), "-o", str(target)])
            self.assertNotEqual(result.exit_code, 0)
            self.assertIn("Unable to parse", result.output)
            self.assertEqual(target.read_text(), previous)
        self.assertNotEqual(runner.invoke(main, []).exit_code, 0)
        self.assertNotEqual(runner.invoke(main, ["-i", "/missing.net"]).exit_code, 0)

    def test_kicad_10_metadata(self):
        modern = NETLIST.replace("(libparts", "(groups) (variants) (libparts", 1)
        modern = modern.replace(
            "(value Gate)",
            '(value Gate) (units (unit (name "A") (pins (pin (num "1")))))',
        )
        modern = modern.replace("(name signal)", '(name signal) (class "Default")')
        output = io.StringIO()
        convert(io.StringIO(modern), output, "top")
        self.assertIn("input signal", output.getvalue())
        self.assertIn("U1 _U1(signal, 1'bz);", output.getvalue())

    def test_invalid_port_is_actionable(self):
        with self.assertRaisesRegex(ValueError, "invalid VerilogModulePort pin"):
            convert(
                io.StringIO(NETLIST.replace('"1"))))', '"99"))))')),
                io.StringIO(),
                "top",
            )


if __name__ == "__main__":
    unittest.main()
