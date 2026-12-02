# MetaTrader NVDA Add-on

## Information

* Authors: hamidrehzaey
* Updated on 02/12/2026
* Download the [stable version](https://github.com/hamidrehzaey/MetaTrader-nvda-addon/releases/download/v2026.3.1/MetaTrader-2026.3.1.nvda-addon)
* Compatibility: NVDA 2022.1 and beyond.

## Overview

This add-on improves accessibility and keyboard navigation in **MetaTrader 4** and **MetaTrader 5**, giving you fast shortcuts to move between panels, manage trades, and export timeframe data.

## Automatic Setup for TA Assistant (MT5)

When you install this add-on (and whenever MetaTrader 5 runs with NVDA), the add-on automatically detects your MetaTrader 5 installation(s) and copies `TA Assistant.ex5` into the corresponding `MQL5\Indicators` folder. If MetaTrader 5 was already open during installation, restart MetaTrader 5 once so `TA Assistant` appears in the Indicators menu.

## Keyboard Shortcuts

### Window and Tab Navigation

| Shortcut | Action | Notes |
| --- | --- | --- |
| `Ctrl+1` | Data Window | Focuses the Data Window list. |
| `Ctrl+2` | Trade Tab | Switches Toolbox/Terminal to the Trade tab (balance and open trades) and focuses it. |
| `Ctrl+3` | Navigator | Focuses the Navigator tree. |
| `Ctrl+4` | Market Watch | Focuses the Market Watch symbols list. |
| `Ctrl+5` | Speak Close Price | Reads the active chart symbol's current Close price immediately from any window without changing focus. |
| `Ctrl+6` | History Tab | Switches Toolbox/Terminal to the History / Account History tab and focuses it. |
| `Ctrl+7` | Toolbox (Mailbox / Code Base) | Switches to and focuses the Toolbox panel. |
| `Ctrl+0` | Experts Tab | Switches Toolbox/Terminal to the Experts tab (where Expert Advisors output is displayed) and focuses it. |

### Reports (History Tab)

| Shortcut | Action | Notes |
| --- | --- | --- |
| `Ctrl+8` | Export Open XML (Excel) Report | Switches to History, triggers Open XML export, and confirms saving. |
| `Ctrl+9` | Export HTML Report | Switches to History, triggers HTML report export, and confirms saving. |

### Order and Trade Management

| Shortcut | Action | Notes |
| --- | --- | --- |
| `Ctrl+Shift+1` | Buy by Market | Opens the New Order dialog and executes a Buy order. |
| `Ctrl+Shift+2` | Sell by Market | Opens the New Order dialog and executes a Sell order. |
| `Ctrl+Shift+3` | Close Open Trade | Closes the selected (or first) open position in Trade. Reports *No open trade* if none are open. |
| `Ctrl+Shift+4` | Modify or Delete Trade | Opens the Modify or Delete dialog for the selected (or first) open trade. |
| `Ctrl+Shift+5` | Modify or Delete Pending Order | Opens the Modify or Delete dialog for the last pending order in the Trade tab. |

### TA Assistant CSV Export (MT5) and Help

| Shortcut | Action | Notes |
| --- | --- | --- |
| `Ctrl+Shift+T` | Export Timeframe CSV | Opens a list of all 21 MT5 timeframes ordered from smallest (`M1`) to largest (`MN1`), switches the active chart, runs `TA Assistant`, and opens the generated CSV file. |
| `Ctrl+Shift+H` | Open Add-on Guide | Opens this guide in Persian if NVDA is set to Persian, or in English otherwise. |

## Notes

* If you update the add-on, press `NVDA+Ctrl+F3` to reload NVDA plugins or restart NVDA.
* For `Ctrl+5` and `Ctrl+Shift+T`, make sure at least one symbol chart is open in MetaTrader.
