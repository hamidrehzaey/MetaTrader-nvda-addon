import appModuleHandler, addonHandler, languageHandler, ui, api, winUser, ctypes, threading, os, shutil, time, wx, gui
from ctypes import wintypes

from keyboardHandler import KeyboardInputGesture
from scriptHandler import script
from NVDAObjects.IAccessible import getNVDAObjectFromEvent
from windowUtils import findDescendantWindow


TIMEFRAMES = (
	("M1", "1 Minute (M1)", 52700),
	("M2", "2 Minutes (M2)", 52701),
	("M3", "3 Minutes (M3)", 52702),
	("M4", "4 Minutes (M4)", 52703),
	("M5", "5 Minutes (M5)", 52704),
	("M6", "6 Minutes (M6)", 52705),
	("M10", "10 Minutes (M10)", 52706),
	("M12", "12 Minutes (M12)", 52707),
	("M15", "15 Minutes (M15)", 52708),
	("M20", "20 Minutes (M20)", 52709),
	("M30", "30 Minutes (M30)", 52710),
	("H1", "1 Hour (H1)", 52711),
	("H2", "2 Hours (H2)", 52712),
	("H3", "3 Hours (H3)", 52713),
	("H4", "4 Hours (H4)", 52714),
	("H6", "6 Hours (H6)", 52715),
	("H8", "8 Hours (H8)", 52716),
	("H12", "12 Hours (H12)", 52717),
	("D1", "Daily (D1)", 52718),
	("W1", "Weekly (W1)", 52719),
	("MN1", "Monthly (MN1)", 52720),
)


class AppModule(appModuleHandler.AppModule):
	scriptCategory = "MetaTrader"

	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		new_lines = '''کندل	کَندِل	0	0
فارکس	فارِکس	0	0
'''
		appdata_folder = os.getenv('APPDATA')
		file_path = os.path.join(appdata_folder, 'nvda', 'speechDicts', 'default.dic')
		if os.path.exists(file_path):
			with open(file_path, 'r', encoding='utf-8') as file:
				content = file.read()
			if new_lines  not in content:
				content += f'{new_lines}'
				with open(file_path, 'a', encoding='utf-8') as file:
					file.write(content)
		else:
			with open(file_path, 'w', encoding='utf-8') as file:
				file.write(f'{new_lines}')
		try:
			self._ensure_ta_assistant()
		except Exception:
			pass

	def _get_exe_dir(self):
		kernel32 = ctypes.windll.kernel32
		PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
		hproc = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, self.processID)
		if not hproc:
			return None
		try:
			buf_len = wintypes.DWORD(1024)
			buf = ctypes.create_unicode_buffer(buf_len.value)
			if kernel32.QueryFullProcessImageNameW(hproc, 0, buf, ctypes.byref(buf_len)):
				return os.path.dirname(buf.value)
		finally:
			kernel32.CloseHandle(hproc)
		return None

	def _read_text_file(self, path):
		for encoding in ("utf-16", "utf-8-sig", "utf-8", "mbcs"):
			try:
				with open(path, "r", encoding=encoding) as f:
					return f.read().strip()
			except Exception:
				continue
		return ""

	def _get_mql5_dir(self):
		exe_dir = self._get_exe_dir()
		appdata = os.getenv('APPDATA') or ''
		mq_dir = os.path.join(appdata, 'MetaQuotes', 'Terminal')
		if exe_dir and os.path.isdir(mq_dir):
			norm_exe = os.path.normcase(os.path.abspath(exe_dir))
			try:
				for entry in os.scandir(mq_dir):
					if not entry.is_dir():
						continue
					origin_file = os.path.join(entry.path, 'origin.txt')
					if os.path.isfile(origin_file):
						origin_val = self._read_text_file(origin_file)
						if origin_val and os.path.normcase(os.path.abspath(origin_val)) == norm_exe:
							portable_mql5 = os.path.join(exe_dir, 'MQL5')
							data_mql5 = os.path.join(entry.path, 'MQL5')
							if os.path.isfile(os.path.join(entry.path, 'portable.txt')) or (os.path.isdir(portable_mql5) and not os.path.isdir(data_mql5)):
								return portable_mql5
							if os.path.isdir(data_mql5):
								return data_mql5
			except OSError:
				pass
		if exe_dir and os.path.isdir(os.path.join(exe_dir, 'MQL5')):
			return os.path.join(exe_dir, 'MQL5')
		if os.path.isdir(mq_dir):
			try:
				for entry in os.scandir(mq_dir):
					candidate = os.path.join(entry.path, 'MQL5')
					if entry.is_dir() and os.path.isdir(candidate):
						return candidate
			except OSError:
				pass
		return None

	def _ensure_ta_assistant(self):
		mql5_dir = self._get_mql5_dir()
		if not mql5_dir:
			return None
		addon_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
		src_file = os.path.join(addon_dir, 'TA Assistant.ex5')
		ind_dir = os.path.join(mql5_dir, 'Indicators')
		dst_file = os.path.join(ind_dir, 'TA Assistant.ex5')
		if os.path.isfile(src_file) and os.path.isdir(ind_dir):
			try:
				if not os.path.isfile(dst_file) or os.path.getsize(dst_file) != os.path.getsize(src_file):
					shutil.copy2(src_file, dst_file)
			except OSError:
				pass
		return mql5_dir

	def script_csv_file(self, gesture):
		labels = [label for _, label, _ in TIMEFRAMES]
		def show_dialog():
			gui.mainFrame.prePopup()
			dlg = wx.SingleChoiceDialog(
				gui.mainFrame,
				"Select timeframe (smallest to largest):",
				"TA Assistant CSV",
				labels
			)
			try:
				if dlg.ShowModal() == wx.ID_OK:
					idx = dlg.GetSelection()
					if 0 <= idx < len(TIMEFRAMES):
						tf_code, label, cmd_id = TIMEFRAMES[idx]
						threading.Thread(
							target=self._run_ta_assistant,
							args=(tf_code, label, cmd_id),
							daemon=True
						).start()
			finally:
				dlg.Destroy()
				gui.mainFrame.postPopup()
		wx.CallAfter(show_dialog)
	script_csv_file.__doc__ = ('opens timeframe selector for TA Assistant csv export')

	def _get_main_hwnd(self):
		fg = api.getForegroundObject()
		if fg:
			hwnd = fg.windowHandle
			root = ctypes.windll.user32.GetAncestor(hwnd, 2) or hwnd
			try:
				findDescendantWindow(root, visible=None, className=None, controlID=32844)
				return root
			except LookupError:
				pass
		found = []
		WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
		user32 = ctypes.windll.user32
		pid = self.processID
		def cb(h, lp):
			if not user32.IsWindowVisible(h):
				return True
			p = wintypes.DWORD()
			user32.GetWindowThreadProcessId(h, ctypes.byref(p))
			if p.value == pid:
				buf = ctypes.create_unicode_buffer(128)
				user32.GetClassNameW(h, buf, 128)
				if "MetaTrader" in buf.value or "MetaQuotes" in buf.value:
					found.append(h)
					return False
			return True
		user32.EnumWindows(WNDENUMPROC(cb), 0)
		return found[0] if found else (fg.windowHandle if fg else None)

	def _find_order_dialog(self, button_id):
		user32 = ctypes.windll.user32
		WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
		pid = self.processID
		found = []
		def cb(h, lp):
			if not user32.IsWindowVisible(h):
				return True
			p = wintypes.DWORD()
			user32.GetWindowThreadProcessId(h, ctypes.byref(p))
			if p.value != pid:
				return True
			buf = ctypes.create_unicode_buffer(64)
			user32.GetClassNameW(h, buf, 64)
			if buf.value == "#32770":
				try:
					btn = findDescendantWindow(h, visible=True, className="Button", controlID=button_id)
					found.append((h, btn))
					return False
				except LookupError:
					pass
			return True
		user32.EnumWindows(WNDENUMPROC(cb), 0)
		return found[0] if found else (None, None)

	def _restore_window(self, prev_id):
		if prev_id in (32844, 10064, 10144, 10328, 10707):
			self._focus_control(prev_id)

	def _place_market_order(self, button_id, label):
		nav = api.getNavigatorObject()
		prev_id = nav.windowControlID if nav else None
		main_hwnd = self._get_main_hwnd()
		if not main_hwnd:
			ui.message(_("Not in a window"))
			return
		user32 = ctypes.windll.user32
		dlg_hwnd, btn_hwnd = self._find_order_dialog(button_id)
		if not dlg_hwnd:
			user32.PostMessageW(main_hwnd, 0x0111, 32848, 0)
			for attempt in range(40):
				time.sleep(0.05)
				dlg_hwnd, btn_hwnd = self._find_order_dialog(button_id)
				if dlg_hwnd:
					break
		if not btn_hwnd:
			ui.message(_("Order dialog not found"))
			return
		if not user32.IsWindowEnabled(btn_hwnd):
			ui.message(_("Order button is disabled"))
			return
		user32.SendMessageW(btn_hwnd, 0x00F5, 0, 0)
		ui.message(label)
		time.sleep(0.05)
		if not winUser.isWindowVisible(dlg_hwnd):
			self._restore_window(prev_id)

	def _focus_control(self, control_id, class_name=None):
		fg_hwnd = self._get_main_hwnd()
		if not fg_hwnd:
			ui.message(_("Not in a window"))
			return False
		try:
			hwnd = findDescendantWindow(fg_hwnd, visible=None, className=class_name, controlID=control_id)
		except LookupError:
			ui.message(_("Not in a window"))
			return False

		if not winUser.isWindowVisible(hwnd):
			TCM_GETITEMCOUNT = 0x1304
			TCM_SETCURFOCUS = 0x1330
			user32 = ctypes.windll.user32
			cur = user32.GetParent(hwnd)
			while cur and cur != fg_hwnd:
				try:
					tab_hwnd = findDescendantWindow(cur, visible=True, className="SysTabControl32", controlID=None)
				except LookupError:
					cur = user32.GetParent(cur)
					continue
				count = user32.SendMessageW(tab_hwnd, TCM_GETITEMCOUNT, 0, 0)
				for idx in range(count):
					user32.SendMessageW(tab_hwnd, TCM_SETCURFOCUS, idx, 0)
					if winUser.isWindowVisible(hwnd):
						break
				if winUser.isWindowVisible(hwnd):
					break
				cur = user32.GetParent(cur)

		if not winUser.isWindowVisible(hwnd):
			ui.message(_("Not in a window"))
			return False

		try:
			obj = getNVDAObjectFromEvent(hwnd, winUser.OBJID_CLIENT, 0)
		except LookupError:
			ui.message(_("Not in a window"))
			return False
		obj.setFocus()
		return True

	def buy(self):
		self._place_market_order(10408, 'buy')

	def script_buy(self, gesture):
		self.buy()
	script_buy.__doc__ = ('buy action')

	def sell(self):
		self._place_market_order(10409, 'sell')

	def script_sell(self, gesture):
		self.sell()
	script_sell.__doc__ = ('sell action')

	def dataWindow(self):
		return self._focus_control(32844)

	def script_DataWindow(self, gesture):
		self.dataWindow()
	script_DataWindow.__doc__ = ('goes to data window')

	def close(self):
		main_hwnd = self._get_main_hwnd()
		if not main_hwnd:
			ui.message(_("Not in a window"))
			return
		try:
			dw_hwnd = findDescendantWindow(main_hwnd, visible=None, className="SysListView32", controlID=32844)
		except LookupError:
			ui.message(_("Not in a window"))
			return
		try:
			old_clip = api.getClipData()
		except Exception:
			old_clip = None
		api.copyToClip("")
		ctypes.windll.user32.SendMessageW(dw_hwnd, 0x0111, 33057, 0)
		try:
			clip_text = api.getClipData()
		except Exception:
			clip_text = ""
		if old_clip:
			try:
				api.copyToClip(old_clip)
			except Exception:
				pass
		lines = [line for line in clip_text.splitlines() if line.strip()]
		close_line = None
		for line in lines:
			if line.split('\t')[0].strip().lower() == 'close':
				close_line = line
				break
		if close_line is None and len(lines) > 6:
			close_line = lines[6]
		if not close_line:
			ui.message(_("No close price"))
			return
		parts = [p.strip() for p in close_line.split('\t') if p.strip()]
		if len(parts) >= 2:
			ui.message(f'{parts[0]} {parts[1]}')
		else:
			ui.message(_("No close price"))

	def script_close(self, gesture):
		self.close()
	script_close.__doc__ = ('reads close in data window')

	def script_Navigator(self, gesture):
		if self._focus_control(10064):
			ui.message('navigator window')
	script_Navigator.__doc__ = ('goes to Navigator')

	def script_Toolbox(self, gesture):
		if self._focus_control(10128):
			ui.message('toolbox window')
	script_Toolbox.__doc__ = ('goes to tool box')

	def script_MarketWatch(self, gesture):
		if self._focus_control(10144):
			ui.message('MarketWatch window')
	script_MarketWatch.__doc__ = ('goes to MarketWatch')

	def trade(self):
		return self._focus_control(10328)

	def script_trade(self, gesture):
		if self.trade():
			ui.message('trade window')
	script_trade.__doc__ = ('goes to trade')

	def _list_process_dialogs(self):
		user32 = ctypes.windll.user32
		WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
		pid = self.processID
		found = set()
		def cb(h, lp):
			if not user32.IsWindowVisible(h):
				return True
			p = wintypes.DWORD()
			user32.GetWindowThreadProcessId(h, ctypes.byref(p))
			if p.value == pid:
				buf = ctypes.create_unicode_buffer(64)
				user32.GetClassNameW(h, buf, 64)
				if buf.value == "#32770":
					found.add(h)
			return True
		user32.EnumWindows(WNDENUMPROC(cb), 0)
		return found

	def _trade_action(self, cmd_id, vk_select, success_msg, empty_msg, restore=False):
		nav = api.getNavigatorObject()
		prev_id = nav.windowControlID if nav else None
		if not self.trade():
			return
		main_hwnd = self._get_main_hwnd()
		try:
			trade_hwnd = findDescendantWindow(main_hwnd, visible=True, className="SysListView32", controlID=10328)
		except LookupError:
			ui.message(_("Not in a window"))
			return
		user32 = ctypes.windll.user32
		LVM_GETITEMCOUNT = 0x1004
		LVM_GETNEXTITEM = 0x100C
		LVNI_SELECTED = 0x0002
		count = user32.SendMessageW(trade_hwnd, LVM_GETITEMCOUNT, 0, 0)
		if count <= 1:
			ui.message(empty_msg)
			self._restore_window(prev_id)
			return
		has_sel = user32.SendMessageW(trade_hwnd, LVM_GETNEXTITEM, -1, LVNI_SELECTED) != -1
		if vk_select == 0x23 or prev_id != 10328 or not has_sel:
			user32.SendMessageW(trade_hwnd, 0x0100, vk_select, 0)
			user32.SendMessageW(trade_hwnd, 0x0101, vk_select, 0)
		toolbox_hwnd = user32.GetParent(trade_hwnd) or main_hwnd
		before_dlgs = self._list_process_dialogs()
		user32.PostMessageW(toolbox_hwnd, 0x0111, cmd_id, 0)
		opened_dlg = False
		new_count = count
		for attempt in range(15):
			time.sleep(0.03)
			new_count = user32.SendMessageW(trade_hwnd, LVM_GETITEMCOUNT, 0, 0)
			after_dlgs = self._list_process_dialogs()
			if after_dlgs - before_dlgs:
				opened_dlg = True
				break
			if new_count < count:
				break
		if opened_dlg or new_count < count:
			ui.message(success_msg)
			if restore and not opened_dlg:
				self._restore_window(prev_id)
		else:
			ui.message(empty_msg)
			self._restore_window(prev_id)

	def script_closeTrade(self, gesture):
		self._trade_action(33033, 0x24, 'trade closed', 'No open trade', restore=True)
	script_closeTrade.__doc__ = ('goes to trade and closes it')

	def script_openModify(self, gesture):
		self._trade_action(33028, 0x24, 'Modify or Delete window', 'No open trade', restore=False)
	script_openModify.__doc__ = ('opens modify or delete ')

	def script_openModifyPendingOrder(self, gesture):
		self._trade_action(33028, 0x23, 'Modify or Delete pending order window', 'No pending order', restore=False)
	script_openModifyPendingOrder.__doc__ = ('opens modify or delete pending order')

	def history(self):
		return self._focus_control(10707)

	def script_history(self, gesture):
		if self.history():
			ui.message('history window')
	script_history.__doc__ = ('goes to history')

	def script_Experts(self, gesture):
		if self._focus_control(10149):
			ui.message('experts window')
	script_Experts.__doc__ = ('goes to Experts')

	def _export_report(self, cmd_id, label):
		if not self.history():
			return
		main_hwnd = self._get_main_hwnd()
		try:
			hist_hwnd = findDescendantWindow(main_hwnd, visible=True, className="SysListView32", controlID=10707)
		except LookupError:
			ui.message(_("Not in a window"))
			return
		user32 = ctypes.windll.user32
		target_hwnd = user32.GetParent(hist_hwnd) or main_hwnd
		before_dlgs = self._list_process_dialogs()
		user32.PostMessageW(target_hwnd, 0x0111, cmd_id, 0)
		save_dlg = None
		save_btn = None
		for attempt in range(40):
			time.sleep(0.05)
			for d in self._list_process_dialogs() - before_dlgs:
				try:
					save_btn = findDescendantWindow(d, visible=True, className="Button", controlID=1)
					save_dlg = d
					break
				except LookupError:
					pass
			if save_dlg:
				break
		if not save_btn:
			ui.message(_("Report dialog not found"))
			return
		user32.SendMessageW(save_btn, 0x00F5, 0, 0)
		confirmed = False
		for attempt in range(15):
			time.sleep(0.05)
			for d in self._list_process_dialogs() - before_dlgs - {save_dlg}:
				try:
					yes_btn = findDescendantWindow(d, visible=True, className="Button", controlID=6)
					user32.SendMessageW(yes_btn, 0x00F5, 0, 0)
					confirmed = True
					break
				except LookupError:
					pass
			if confirmed or not winUser.isWindowVisible(save_dlg):
				break
		ui.message(label)

	def script_report_xlsx(self, gesture):
		self._export_report(33115, 'Open XML')
	script_report_xlsx.__doc__ = ('opens xlsx file')

	def script_report_html(self, gesture):
		self._export_report(33116, 'html')
	script_report_html.__doc__ = ('opens html file')


	def _find_menu_id(self, hmenu, target_text):
		user32 = ctypes.windll.user32
		MF_BYPOSITION = 0x0400
		cnt = user32.GetMenuItemCount(hmenu)
		for j in range(cnt):
			mid = user32.GetMenuItemID(hmenu, j)
			buf = ctypes.create_unicode_buffer(128)
			user32.GetMenuStringW(hmenu, j, buf, 128, MF_BYPOSITION)
			if target_text.lower() in buf.value.lower():
				return mid
			sub = user32.GetSubMenu(hmenu, j)
			if sub:
				res = self._find_menu_id(sub, target_text)
				if res is not None:
					return res
		return None

	def _get_active_chart_title(self, main_hwnd):
		user32 = ctypes.windll.user32
		try:
			mdi_hwnd = findDescendantWindow(main_hwnd, visible=True, className="MDIClient", controlID=None)
		except LookupError:
			return ""
		WM_MDIGETACTIVE = 0x0229
		active = user32.SendMessageW(mdi_hwnd, WM_MDIGETACTIVE, 0, 0)
		if not active:
			return ""
		length = user32.GetWindowTextLengthW(active)
		buf = ctypes.create_unicode_buffer(length + 1)
		user32.GetWindowTextW(active, buf, length + 1)
		return buf.value

	def symbol(self):
		main_hwnd = self._get_main_hwnd()
		if main_hwnd:
			title = self._get_active_chart_title(main_hwnd)
			if ',' in title:
				return title.split(',', 1)[0].strip()
			try:
				dw_hwnd = findDescendantWindow(main_hwnd, visible=None, className="SysListView32", controlID=32844)
				try:
					old_clip = api.getClipData()
				except Exception:
					old_clip = None
				api.copyToClip("")
				ctypes.windll.user32.SendMessageW(dw_hwnd, 0x0111, 33057, 0)
				clip_text = api.getClipData() or ""
				if old_clip:
					try:
						api.copyToClip(old_clip)
					except Exception:
						pass
				first_line = clip_text.splitlines()[0] if clip_text else ""
				if ',' in first_line:
					return first_line.split(',', 1)[0].strip()
			except Exception:
				pass
		return None

	def _dismiss_ta_alerts(self, before_dlgs=None):
		user32 = ctypes.windll.user32
		for d in self._list_process_dialogs():
			if before_dlgs is not None and d in before_dlgs:
				continue
			length = user32.GetWindowTextLengthW(d)
			buf = ctypes.create_unicode_buffer(length + 1)
			user32.GetWindowTextW(d, buf, length + 1)
			if buf.value.startswith("TA Assistant ("):
				try:
					btn = findDescendantWindow(d, visible=True, className="Button", controlID=2)
					user32.SendMessageW(btn, 0x00F5, 0, 0)
				except LookupError:
					pass

	def _run_ta_assistant(self, tf_code, label, cmd_id):
		mql5_dir = self._ensure_ta_assistant()
		if not mql5_dir:
			ui.message(_("MetaTrader 5 MQL5 folder not found"))
			return
		main_hwnd = self._get_main_hwnd()
		if not main_hwnd:
			ui.message(_("Not in a window"))
			return
		sym = self.symbol()
		if not sym:
			ui.message(_("No open chart symbol"))
			return
		ui.message(f'{label} csv file')
		self._dismiss_ta_alerts()
		user32 = ctypes.windll.user32
		user32.PostMessageW(main_hwnd, 0x0111, cmd_id, 0)
		for attempt in range(25):
			time.sleep(0.06)
			title = self._get_active_chart_title(main_hwnd)
			if f',{tf_code}' in title:
				break
		hmenu = user32.GetMenu(main_hwnd)
		ta_id = self._find_menu_id(hmenu, "TA Assistant") if hmenu else None
		if ta_id is None:
			ui.message(_("TA Assistant not found in Indicators menu. Please restart MetaTrader."))
			return
		csv_path = os.path.join(mql5_dir, 'Files', f'{sym}_{tf_code}.csv')
		prev_mtime = os.path.getmtime(csv_path) if os.path.isfile(csv_path) else 0
		before_dlgs = self._list_process_dialogs()
		user32.PostMessageW(main_hwnd, 0x0111, ta_id, 0)
		ok_btn = None
		for attempt in range(40):
			time.sleep(0.05)
			for d in self._list_process_dialogs() - before_dlgs:
				# Handle "Do you really want to attach 'TA Assistant' instead of 'TA Assistant'..."
				try:
					yes_btn = findDescendantWindow(d, visible=True, className="Button", controlID=6)
					user32.SendMessageW(yes_btn, 0x00F5, 0, 0)
					continue
				except LookupError:
					pass
				try:
					ok_btn = findDescendantWindow(d, visible=True, className="Button", controlID=1)
					break
				except LookupError:
					pass
			if ok_btn:
				break
		if not ok_btn:
			ui.message(_("TA Assistant dialog did not open"))
			return
		user32.SendMessageW(ok_btn, 0x00F5, 0, 0)
		ready = False
		for attempt in range(30):
			time.sleep(0.2)
			self._dismiss_ta_alerts(before_dlgs)
			if os.path.isfile(csv_path):
				try:
					if os.path.getmtime(csv_path) > prev_mtime or prev_mtime == 0:
						if os.path.getsize(csv_path) > 0:
							ready = True
							break
				except OSError:
					pass
		time.sleep(0.2)
		self._dismiss_ta_alerts(before_dlgs)
		if not ready and os.path.isfile(csv_path):
			ready = True
		if ready:
			ctypes.windll.shell32.ShellExecuteW(None, "open", csv_path, None, None, 1)
		else:
			ui.message(_("CSV file not created"))

	def _start_timeframe(self, tf_code):
		for code, label, cmd_id in TIMEFRAMES:
			if code == tf_code:
				threading.Thread(target=self._run_ta_assistant, args=(code, label, cmd_id), daemon=True).start()
				return

	def script_hourly(self, gesture):
		self._start_timeframe("H1")
	script_hourly.__doc__ = ('changes time frame to 1 hour and creates hourly csv file with TAAssistant')

	def script_four_hours(self, gesture):
		self._start_timeframe("H4")
	script_four_hours.__doc__ = ('changes time frame to 4 hours and creates 4 hours csv file with TAAssistant')

	def script_daily(self, gesture):
		self._start_timeframe("D1")
	script_daily.__doc__ = ('changes time frame to daily and creates daily csv file with TAAssistant')

	def script_weekly(self, gesture):
		self._start_timeframe("W1")
	script_weekly.__doc__ = ('changes time frame to weekly and creates weekly csv file with TAAssistant')

	def script_monthly(self, gesture):
		self._start_timeframe("MN1")
	script_monthly.__doc__ = ('changes time frame to monthly and creates monthly csv file with TAAssistant')

	def script_addonHelp(self, gesture):
		doc_path = None
		try:
			addon = addonHandler.getCodeAddon()
			if addon:
				doc_path = addon.getDocFilePath()
		except Exception:
			doc_path = None
		if not doc_path or not os.path.isfile(doc_path):
			addon_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
			lang = (languageHandler.getLanguage() or "en").split("_")[0].lower()
			candidate = os.path.join(addon_dir, "doc", lang, "readme.html")
			doc_path = candidate if os.path.isfile(candidate) else os.path.join(addon_dir, "doc", "en", "readme.html")
		if os.path.isfile(doc_path):
			os.startfile(doc_path)
		else:
			ui.message(_("Help file not found"))
	script_addonHelp.__doc__ = ('opens add-on user guide in NVDA language')

	__gestures = {
		"kb:control+1": "DataWindow",
		"kb:control+2": "trade",
		"kb:control+3": "Navigator",
		"kb:control+4": "MarketWatch",
		"kb:control+5": "close",
		"kb:control+6": "history",
		"kb:control+7": "Toolbox",
		"kb:control+8": "report_xlsx",
		"kb:control+9": "report_html",
		"kb:control+0": "Experts",

		"kb:control+shift+1": "buy",
		"kb:control+shift+2": "sell",
		"kb:control+shift+3": "closeTrade",
		"kb:control+shift+4": "openModify",
		"kb:control+shift+5": "openModifyPendingOrder",
		"kb:control+shift+t": "csv_file",
		"kb:control+shift+h": "addonHelp",
	}
