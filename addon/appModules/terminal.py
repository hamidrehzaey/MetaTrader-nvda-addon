import appModuleHandler, addonHandler, languageHandler, ui, api, winUser, mouseHandler, os, ctypes, time
from ctypes import wintypes
from keyboardHandler import KeyboardInputGesture
from scriptHandler import script
from NVDAObjects.IAccessible import getNVDAObjectFromEvent
from windowUtils import findDescendantWindow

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

	def _get_main_hwnd(self):
		fg = api.getForegroundObject()
		if fg:
			hwnd = fg.windowHandle
			root = ctypes.windll.user32.GetAncestor(hwnd, 2) or hwnd
			try:
				findDescendantWindow(root, visible=None, className=None, controlID=35443)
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

	def _find_order_dialog_button(self, text_prefix):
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
				btns = []
				def child_cb(ch, clp):
					if not user32.IsWindowVisible(ch):
						return True
					cbuf = ctypes.create_unicode_buffer(64)
					user32.GetClassNameW(ch, cbuf, 64)
					if cbuf.value == "Button":
						tbuf = ctypes.create_unicode_buffer(128)
						user32.GetWindowTextW(ch, tbuf, 128)
						if tbuf.value.strip().lower().startswith(text_prefix):
							btns.append(ch)
							return False
					return True
				user32.EnumChildWindows(h, WNDENUMPROC(child_cb), 0)
				if btns:
					found.append((h, btns[0]))
					return False
			return True
		user32.EnumWindows(WNDENUMPROC(cb), 0)
		return found[0] if found else (None, None)

	def _restore_window(self, prev_id):
		if prev_id in (35443, 35439, 35441, 33217, 33208):
			self._focus_control(prev_id)

	def _place_market_order(self, text_prefix, fallback_shifts, label):
		nav = api.getNavigatorObject()
		prev_id = nav.windowControlID if nav else None
		main_hwnd = self._get_main_hwnd()
		if not main_hwnd:
			ui.message(_("Not in a window"))
			return
		user32 = ctypes.windll.user32
		dlg_hwnd, btn_hwnd = self._find_order_dialog_button(text_prefix)
		if not dlg_hwnd:
			user32.PostMessageW(main_hwnd, 0x0111, 33266, 0)
			for attempt in range(40):
				time.sleep(0.05)
				dlg_hwnd, btn_hwnd = self._find_order_dialog_button(text_prefix)
				if dlg_hwnd:
					break
		if btn_hwnd:
			if not user32.IsWindowEnabled(btn_hwnd):
				ui.message(_("Order button is disabled"))
				return
			user32.SendMessageW(btn_hwnd, 0x00F5, 0, 0)
			ui.message(label)
			time.sleep(0.05)
			if not winUser.isWindowVisible(dlg_hwnd):
				self._restore_window(prev_id)
			return
		# Fallback if UI is non-English
		if not self.trade():
			return
		KeyboardInputGesture.fromName('home').send()
		KeyboardInputGesture.fromName('applications').send()
		KeyboardInputGesture.fromName('downarrow').send()
		KeyboardInputGesture.fromName('enter').send()
		time.sleep(0.25)
		for step in range(fallback_shifts):
			KeyboardInputGesture.fromName('shift+tab').send()
		KeyboardInputGesture.fromName('space').send()
		ui.message(label)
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
			WM_LBUTTONDOWN = 0x0201
			WM_LBUTTONUP = 0x0202
			user32 = ctypes.windll.user32
			cur = user32.GetParent(hwnd)
			while cur and cur != fg_hwnd:
				try:
					tab_hwnd = findDescendantWindow(cur, visible=True, className="SysTabControl32", controlID=None)
				except LookupError:
					tab_hwnd = None
				if tab_hwnd:
					count = user32.SendMessageW(tab_hwnd, TCM_GETITEMCOUNT, 0, 0)
					for idx in range(count):
						user32.SendMessageW(tab_hwnd, TCM_SETCURFOCUS, idx, 0)
						if winUser.isWindowVisible(hwnd):
							break
				else:
					try:
						tab_hwnd = findDescendantWindow(cur, visible=True, className=None, controlID=1137)
					except LookupError:
						tab_hwnd = None
					if tab_hwnd:
						rect = wintypes.RECT()
						user32.GetClientRect(tab_hwnd, ctypes.byref(rect))
						y = max(1, (rect.bottom - rect.top) // 2)
						for x in range(10, max(11, rect.right - 5), 25):
							lparam = (y << 16) | (x & 0xFFFF)
							user32.SendMessageW(tab_hwnd, WM_LBUTTONDOWN, 1, lparam)
							user32.SendMessageW(tab_hwnd, WM_LBUTTONUP, 0, lparam)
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
		self._place_market_order('buy', 2, 'buy')

	def script_buy(self, gesture):
		self.buy()
	script_buy.__doc__ = ('buy action')

	def sell(self):
		self._place_market_order('sell', 3, 'sell')

	def script_sell(self, gesture):
		self.sell()
	script_sell.__doc__ = ('sell action')

	def dataWindow(self):
		return self._focus_control(35443)

	def script_DataWindow(self, gesture):
		if self.dataWindow():
			ui.message('data window')
	script_DataWindow.__doc__ = ('goes to data window')

	def close(self):
		main_hwnd = self._get_main_hwnd()
		if not main_hwnd:
			ui.message(_("Not in a window"))
			return
		try:
			dw_hwnd = findDescendantWindow(main_hwnd, visible=None, className="SysListView32", controlID=35443)
		except LookupError:
			ui.message(_("Not in a window"))
			return
		try:
			old_clip = api.getClipData()
		except Exception:
			old_clip = None
		api.copyToClip("")
		ctypes.windll.user32.SendMessageW(dw_hwnd, 0x0111, 57634, 0)
		try:
			clip_text = api.getClipData()
		except Exception:
			clip_text = ""
		if not clip_text:
			nav = api.getNavigatorObject()
			prev_id = nav.windowControlID if nav else None
			if self.dataWindow():
				KeyboardInputGesture.fromName('control+c').send()
				time.sleep(0.05)
				try:
					clip_text = api.getClipData()
				except Exception:
					clip_text = ""
				self._restore_window(prev_id)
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
	script_close.__doc__ = ('close action')

	def script_Navigator(self, gesture):
		if self._focus_control(35439):
			ui.message('navigator window')
	script_Navigator.__doc__ = ('goes to Navigator')

	def script_Toolbox(self, gesture):
		if self._focus_control(33212):
			ui.message('toolbox window')
	script_Toolbox.__doc__ = ('goes to tool box')

	def script_MarketWatch(self, gesture):
		if self._focus_control(35441):
			ui.message('MarketWatch window')
	script_MarketWatch.__doc__ = ('goes to MarketWatch')

	def trade(self):
		return self._focus_control(33217)

	def script_trade(self, gesture):
		if self.trade():
			ui.message('trade window')
	script_trade.__doc__ = ('goes to trade')

	def _trade_context_action(self, vk_select, down_count, message_text, empty_msg, restore=False):
		nav = api.getNavigatorObject()
		prev_id = nav.windowControlID if nav else None
		if not self.trade():
			return
		main_hwnd = self._get_main_hwnd()
		try:
			trade_hwnd = findDescendantWindow(main_hwnd, visible=True, className="SysListView32", controlID=33217)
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
		if vk_select == 0x23 or prev_id != 33217 or not has_sel:
			user32.SendMessageW(trade_hwnd, 0x0100, vk_select, 0)
			user32.SendMessageW(trade_hwnd, 0x0101, vk_select, 0)
		KeyboardInputGesture.fromName('applications').send()
		time.sleep(0.05)
		for step in range(down_count):
			KeyboardInputGesture.fromName('downarrow').send()
		KeyboardInputGesture.fromName('enter').send()
		ui.message(message_text)
		if restore:
			time.sleep(0.05)
			self._restore_window(prev_id)

	def script_closeTrade(self, gesture):
		self._trade_context_action(0x24, 2, 'trade closed', 'No open trade', restore=True)
	script_closeTrade.__doc__ = ('goes to trade and closes it')

	def script_openModify(self, gesture):
		self._trade_context_action(0x24, 3, 'Modify or Delete window', 'No open trade', restore=False)
	script_openModify.__doc__ = ('opens modify or delete ')

	def script_openModifyPendingOrder(self, gesture):
		self._trade_context_action(0x23, 3, 'Modify or Delete pending order window', 'No pending order', restore=False)
	script_openModifyPendingOrder.__doc__ = ('opens modify or delete pending order')

	def history(self):
		return self._focus_control(33208)

	def script_history(self, gesture):
		if self.history():
			ui.message('history window')
	script_history.__doc__ = ('goes to history')

	def script_Experts(self, gesture):
		if self._focus_control(35434):
			ui.message('experts window')
	script_Experts.__doc__ = ('goes to Experts')

	def script_report_xlsx(self, gesture):
		if not self.history():
			return
		KeyboardInputGesture.fromName('applications').send(), KeyboardInputGesture.fromName('uparrow').send(), KeyboardInputGesture.fromName('uparrow').send(), KeyboardInputGesture.fromName('uparrow').send(), KeyboardInputGesture.fromName('uparrow').send(), KeyboardInputGesture.fromName('uparrow').send(), KeyboardInputGesture.fromName('uparrow').send(), KeyboardInputGesture.fromName('uparrow').send(), KeyboardInputGesture.fromName('enter').send(), KeyboardInputGesture.fromName('enter').send(), KeyboardInputGesture.fromName('enter').send(), KeyboardInputGesture.fromName('alt+y').send(), ui.message('Open XML')
	script_report_xlsx.__doc__ = ('opens xlsx file')

	def script_report_html(self, gesture):
		if not self.history():
			return
		KeyboardInputGesture.fromName('applications').send(), KeyboardInputGesture.fromName('uparrow').send(), KeyboardInputGesture.fromName('uparrow').send(), KeyboardInputGesture.fromName('uparrow').send(), KeyboardInputGesture.fromName('uparrow').send(), KeyboardInputGesture.fromName('uparrow').send(), KeyboardInputGesture.fromName('uparrow').send(), KeyboardInputGesture.fromName('uparrow').send(), KeyboardInputGesture.fromName('enter').send(), KeyboardInputGesture.fromName('uparrow').send(), KeyboardInputGesture.fromName('enter').send(), KeyboardInputGesture.fromName('enter').send(), KeyboardInputGesture.fromName('alt+y').send(), ui.message('html')
	script_report_html.__doc__ = ('opens html file')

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
		"kb:control+shift+h": "addonHelp",
	}
