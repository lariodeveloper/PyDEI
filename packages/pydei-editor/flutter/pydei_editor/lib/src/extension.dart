import 'dart:async';
import 'dart:convert';

import 'package:flet/flet.dart';
import 'package:flutter/widgets.dart';
import 'package:webview_flutter_windows/webview_windows.dart';

class Extension extends FletExtension {
  @override
  Widget? createWidget(Key? key, Control control) {
    if (control.type != "PydeiCodeEditor") return null;
    return _CodeEditor(control: control);
  }
}

class _CodeEditor extends StatefulWidget {
  final Control control;
  const _CodeEditor({required this.control});
  @override
  State<_CodeEditor> createState() => _CodeEditorState();
}

class _CodeEditorState extends State<_CodeEditor> {
  final _wv = WebviewController();
  bool _ready = false; // WebView created
  bool _loaded = false; // page and Monaco loaded
  String? _sentConfig;
  int _nextId = 0;
  final Map<int, Completer<String>> _pending = {};
  final List<String> _queue = []; // messages sent by Python before the page loaded

  @override
  void initState() {
    super.initState();
    widget.control.addInvokeMethodListener(_invoke);
    _init();
  }

  Map<String, dynamic> _config() {
    final c = widget.control;
    return {
      "dark": c.getBool("dark", true)!,
      "aria_label": c.getString("aria_label", "Code editor")!,
      "shortcuts": (c.get("shortcuts") as List?)?.map((e) => "$e").toList() ?? [],
    };
  }

  Future<void> _init() async {
    await _wv.initialize();
    await _wv.addVirtualHostNameMapping("pydei.editor",
        widget.control.getString("web_dir", "")!, WebviewHostResourceAccessKind.allow);
    await _wv.addVirtualHostNameMapping("pydei.monaco",
        widget.control.getString("monaco_dir", "")!, WebviewHostResourceAccessKind.allow);
    _wv.webMessage.listen(_onMessage);
    await _wv.loadUrl("https://pydei.editor/index.html");
    if (mounted) setState(() => _ready = true);
  }

  void _onMessage(dynamic m) {
    final msg = m is String ? jsonDecode(m) : m;
    if (msg is! Map) return;
    switch (msg["type"]) {
      case "loaded":
        final config = _config();
        _sentConfig = jsonEncode(config);
        _loaded = true;
        _wv.postWebMessage(jsonEncode({
          ...config,
          "type": "init",
        }));
        for (final queued in _queue) {
          _wv.postWebMessage(queued);
        }
        _queue.clear();
      case "reply":
        _pending.remove(msg["id"])?.complete(jsonEncode(msg["result"]));
      case "ready":
        widget.control.triggerEvent("ready", "{}");
      case "change":
        widget.control.triggerEvent(
            "change", jsonEncode({"uri": msg["uri"], "dirty": msg["dirty"]}));
      case "edit":
        widget.control.triggerEvent(
            "edit", jsonEncode({"uri": msg["uri"], "changes": msg["changes"]}));
      case "shortcut":
        widget.control.triggerEvent("shortcut", jsonEncode({"key": msg["key"]}));
      case "complete":
      case "resolve":
      case "definition":
      case "goto":
        widget.control.triggerEvent(msg["type"] as String, jsonEncode(msg));
    }
  }

  Future<void> _send(String message) async {
    if (_loaded) {
      await _wv.postWebMessage(message);
    } else {
      _queue.add(message);
    }
  }

  Future<dynamic> _invoke(String name, dynamic args) async {
    switch (name) {
      case "post":
        await _send(args["json"] as String);
      case "focus":
        await _wv.focus();
        await _send(jsonEncode({"type": "focus"}));
      case "request":
        final id = _nextId++;
        final c = Completer<String>();
        _pending[id] = c;
        final req = jsonDecode(args["json"] as String) as Map;
        req["type"] = "request";
        req["id"] = id;
        await _send(jsonEncode(req));
        return await c.future;
    }
    return null;
  }

  void _syncConfig() {
    if (!_loaded) return;
    final config = _config();
    final encoded = jsonEncode(config);
    if (encoded == _sentConfig) return;
    _sentConfig = encoded;
    _wv.postWebMessage(jsonEncode({...config, "type": "config"}));
  }

  @override
  void dispose() {
    widget.control.removeInvokeMethodListener(_invoke);
    for (final c in _pending.values) {
      c.completeError(StateError("code editor disposed"));
    }
    _pending.clear();
    _wv.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    _syncConfig(); // dark, shortcuts and aria_label changes reach the page
    return LayoutControl(
      control: widget.control,
      child: _ready
          ? Focus(
              onFocusChange: (focused) {
                if (focused) {
                  _wv.focus();
                  _wv.postWebMessage(jsonEncode({"type": "focus"}));
                }
              },
              child: Webview(_wv),
            )
          : const SizedBox.shrink(),
    );
  }
}
