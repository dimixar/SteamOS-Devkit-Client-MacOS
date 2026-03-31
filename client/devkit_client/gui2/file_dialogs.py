import os
import platform
import logging

import xdialog

logger = logging.getLogger(__name__)


def _chdir_to(current_path, is_file=False):
    if not current_path:
        return
    candidate = os.path.dirname(current_path) if is_file else current_path
    while candidate and not os.path.isdir(candidate):
        parent = os.path.dirname(candidate)
        if parent == candidate:
            return
        candidate = parent
    if candidate:
        os.chdir(candidate)


def browse_directory(title, current_path=''):
    if platform.system() == 'Windows':
        return _browse_directory_win32(title, current_path)
    original_dir = os.getcwd()
    try:
        _chdir_to(current_path)
        result = xdialog.directory(title)
        return result if result else ''
    except Exception as e:
        logger.error(f'File dialog error: {e}')
        return ''
    finally:
        os.chdir(original_dir)


def browse_file(title, current_path='', filetypes=None):
    if platform.system() == 'Windows':
        return _browse_file_win32(title, current_path, filetypes)
    original_dir = os.getcwd()
    try:
        _chdir_to(current_path, is_file=True)
        kwargs = {}
        if filetypes:
            kwargs['filetypes'] = filetypes
        result = xdialog.open_file(title, **kwargs)
        return result if result else ''
    except Exception as e:
        logger.error(f'File dialog error: {e}')
        return ''
    finally:
        os.chdir(original_dir)


def _get_initial_dir(current_path, is_file=False):
    if not current_path:
        return None
    candidate = os.path.dirname(current_path) if is_file else current_path
    while candidate and not os.path.isdir(candidate):
        parent = os.path.dirname(candidate)
        if parent == candidate:
            return None
        candidate = parent
    return candidate if candidate else None


def _browse_directory_win32(title, current_path):
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        kwargs = {'title': title, 'mustexist': True}
        initial_dir = _get_initial_dir(current_path)
        if initial_dir:
            kwargs['initialdir'] = initial_dir
        result = filedialog.askdirectory(**kwargs)
        root.destroy()
        return result if result else ''
    except Exception as e:
        logger.error(f'File dialog error: {e}')
        return ''


def _browse_file_win32(title, current_path, filetypes):
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        kwargs = {'title': title}
        initial_dir = _get_initial_dir(current_path, is_file=True)
        if initial_dir:
            kwargs['initialdir'] = initial_dir
        if filetypes:
            kwargs['filetypes'] = filetypes
        result = filedialog.askopenfilename(**kwargs)
        root.destroy()
        return result if result else ''
    except Exception as e:
        logger.error(f'File dialog error: {e}')
        return ''
