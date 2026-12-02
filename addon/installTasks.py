import os
import shutil
import winreg


def _read_text_file(path):
	for encoding in ("utf-16", "utf-8-sig", "utf-8", "mbcs"):
		try:
			with open(path, "r", encoding=encoding) as f:
				return f.read().strip()
		except Exception:
			continue
	return ""


def find_mt5_indicator_dirs():
	"""Find all MetaTrader 5 MQL5\\Indicators directories on this system."""
	candidates = []
	seen = set()

	def add_mt5_root(root_dir):
		if not root_dir:
			return
		ind_dir = os.path.join(root_dir, "MQL5", "Indicators")
		if os.path.isdir(ind_dir):
			norm = os.path.normcase(os.path.abspath(ind_dir))
			if norm not in seen:
				seen.add(norm)
				candidates.append(ind_dir)

	appdata = os.getenv("APPDATA") or ""
	mq_terminal_dir = os.path.join(appdata, "MetaQuotes", "Terminal")
	if os.path.isdir(mq_terminal_dir):
		try:
			for entry in os.scandir(mq_terminal_dir):
				if not entry.is_dir():
					continue
				add_mt5_root(entry.path)
				origin_file = os.path.join(entry.path, "origin.txt")
				if os.path.isfile(origin_file):
					origin_path = _read_text_file(origin_file)
					if origin_path:
						add_mt5_root(origin_path)
		except OSError:
			pass

	for env_var in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432", "LOCALAPPDATA", "APPDATA"):
		base = os.getenv(env_var)
		if not base or not os.path.isdir(base):
			continue
		try:
			for entry in os.scandir(base):
				if entry.is_dir() and os.path.isfile(os.path.join(entry.path, "terminal64.exe")):
					add_mt5_root(entry.path)
		except OSError:
			pass

	uninstall_paths = (
		(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
		(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
		(winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
	)
	for hive, subkey in uninstall_paths:
		try:
			with winreg.OpenKey(hive, subkey) as key:
				count = winreg.QueryInfoKey(key)[0]
				for idx in range(count):
					try:
						name = winreg.EnumKey(key, idx)
						with winreg.OpenKey(key, name) as item:
							for val_name in ("InstallLocation", "DisplayIcon"):
								try:
									val, _ = winreg.QueryValueEx(item, val_name)
								except OSError:
									continue
								if not isinstance(val, str):
									continue
								val = val.strip().strip('"')
								if "," in val:
									val = val.split(",", 1)[0].strip().strip('"')
								if val.lower().endswith("terminal64.exe"):
									add_mt5_root(os.path.dirname(val))
								elif os.path.isdir(val) and os.path.isfile(os.path.join(val, "terminal64.exe")):
									add_mt5_root(val)
					except OSError:
						continue
		except OSError:
			continue

	return candidates


def install_ta_assistant():
	addon_dir = os.path.dirname(os.path.abspath(__file__))
	src_file = os.path.join(addon_dir, "TA Assistant.ex5")
	if not os.path.isfile(src_file):
		return
	src_size = os.path.getsize(src_file)
	for ind_dir in find_mt5_indicator_dirs():
		dst_file = os.path.join(ind_dir, "TA Assistant.ex5")
		try:
			if os.path.isfile(dst_file) and os.path.getsize(dst_file) == src_size:
				continue
			shutil.copy2(src_file, dst_file)
		except OSError:
			pass


def onInstall():
	install_ta_assistant()
