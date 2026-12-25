"""The fonts installed in Windows (Windows-specific code)."""

import sys


def installed_fonts() -> dict[str, bool]:
    """The font families by name, and whether each one has symbols instead of letters.

    They come from DirectWrite, as in Flutter: in the older GDI, "Arial Black" is a family, and
    Flutter would silently draw it with the default font.
    """
    if sys.platform != "win32":
        return {}
    import ctypes
    import uuid

    def call(this: ctypes.c_void_p, index: int, *args: object, result: type = ctypes.HRESULT):
        """Call the method `index` of a COM object."""
        methods = ctypes.cast(this, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
        types = [ctypes.c_void_p, *(type(arg) for arg in args)]
        return ctypes.WINFUNCTYPE(result, *types)(methods[index])(this, *args)

    def get(this: ctypes.c_void_p, index: int, *args: object) -> ctypes.c_void_p:
        """The object that the method returns. The caller releases it."""
        found = ctypes.c_void_p()
        call(this, index, *args, ctypes.pointer(found))
        objects.append(found)
        return found

    uint = ctypes.c_uint32
    objects: list[ctypes.c_void_p] = []
    fonts: dict[str, bool] = {}
    try:
        factory = ctypes.c_void_p()
        iid = uuid.UUID("b859ee5a-d838-4b5b-a2e8-1adc7d93db48").bytes_le  # IDWriteFactory
        ctypes.OleDLL("dwrite").DWriteCreateFactory(0, iid, ctypes.byref(factory))
        objects.append(factory)
        collection = ctypes.c_void_p()  # GetSystemFontCollection
        call(factory, 3, ctypes.pointer(collection), ctypes.c_int(0))
        objects.append(collection)
        for i in range(call(collection, 3, result=ctypes.c_uint32)):  # GetFontFamilyCount
            family = get(collection, 4, uint(i))  # GetFontFamily
            names = get(family, 6)  # GetFamilyNames
            index, exists = uint(), ctypes.c_int()
            locale = ctypes.c_wchar_p("en-us")
            call(names, 4, locale, ctypes.pointer(index), ctypes.pointer(exists))  # FindLocaleName
            index = index if exists else uint(0)
            length = uint()
            call(names, 7, index, ctypes.pointer(length))  # GetStringLength
            name = ctypes.create_unicode_buffer(length.value + 1)
            text = ctypes.cast(name, ctypes.c_wchar_p)
            call(names, 8, index, text, uint(len(name)))  # GetString
            font = get(family, 5, uint(0))  # GetFont
            fonts[name.value] = bool(call(font, 7, result=ctypes.c_int))  # IsSymbolFont
    finally:
        for found in reversed(objects):
            call(found, 2, result=ctypes.c_uint32)  # Release
    return dict(sorted(fonts.items(), key=lambda font: font[0].lower()))
