# Test tools

Scripts used to verify the firmware on a PC. The results are in the [test report](../docs/TEST_REPORT.md).

| Tool | Checks |
|---|---|
| `pin_audit.py` | Every pin and define in the board definition against an allowed list |
| `elf_audit.py` | Clocks, motor timers and sensor addresses inside the compiled firmware |
| `ibus_test` | The iBUS receiver parser, including bad and truncated frames |
| `qmc5883p_test` | The compass driver against a simulated chip |
| `sitl_cli_test.py` | The CLI settings, loaded into INAV's simulator and read back |
| `mutate_swap_motors.py` | Swaps motor pins on purpose, to prove the audits catch it |
| `run_all.ps1` | Runs the whole suite on Windows |

They run from inside an INAV source tree with the patch applied, which also adds the CLI files they read. `run_all.ps1` expects the Windows folder layout given in its header.
