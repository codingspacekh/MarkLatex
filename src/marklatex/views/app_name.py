"""The app's name in a Mac's menu bar.

The installed MarkLatex.app has it in its Info.plist. Run from its code, the program
is Python, so the menu bar would say "Python": this tells macOS the name before the
window is made (the Objective-C runtime, reached with ctypes, as PyObjC would).
Anything that goes wrong just leaves "Python": it never stops the app.
"""
import ctypes
import ctypes.util
import sys


def name_the_app(name):
    if sys.platform != "darwin" or getattr(sys, "frozen", False):
        return
    try:
        objc = ctypes.cdll.LoadLibrary(ctypes.util.find_library("objc"))
        ctypes.cdll.LoadLibrary(ctypes.util.find_library("Foundation"))
        objc.objc_getClass.restype = ctypes.c_void_p
        objc.sel_registerName.restype = ctypes.c_void_p
        send = objc.objc_msgSend

        def call(target, selector, *arguments, types=()):
            send.restype = ctypes.c_void_p
            send.argtypes = [ctypes.c_void_p, ctypes.c_void_p, *types]
            return send(target, objc.sel_registerName(selector), *arguments)

        def text(words):
            return call(objc.objc_getClass(b"NSString"), b"stringWithUTF8String:", words.encode(),
                        types=[ctypes.c_char_p])

        bundle = call(objc.objc_getClass(b"NSBundle"), b"mainBundle")
        info = call(bundle, b"localizedInfoDictionary") or call(bundle, b"infoDictionary")
        if info:
            call(info, b"setObject:forKey:", text(name), text("CFBundleName"),
                 types=[ctypes.c_void_p, ctypes.c_void_p])
    except (OSError, AttributeError, TypeError):
        pass
