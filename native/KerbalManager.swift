import Cocoa
import WebKit

final class VectorWebView: WKWebView {
    override func willOpenMenu(_ menu: NSMenu, with event: NSEvent) {
        super.willOpenMenu(menu, with: event)
        for item in menu.items where item.tag == WebMenuItemTagReload
            || item.action == #selector(WKWebView.reload(_:))
            || item.action == #selector(WKWebView.reloadFromOrigin(_:)) {
            menu.removeItem(item)
        }
    }
}

final class WindowDragArea: NSView {
    var isDraggingEnabled = false
    var excludedRects: [NSRect] = []
    override var isFlipped: Bool { true }
    override func hitTest(_ point: NSPoint) -> NSView? {
        let local = convert(point, from: superview)
        guard isDraggingEnabled, bounds.contains(local), !excludedRects.contains(where: { $0.contains(local) }) else { return nil }
        return self
    }
    override var mouseDownCanMoveWindow: Bool { true }
    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }
    override func mouseDown(with event: NSEvent) {
        guard let window else { return }
        window.performDrag(with: event)
    }
}

final class AppDelegate: NSObject, NSApplicationDelegate, NSWindowDelegate, WKNavigationDelegate, WKScriptMessageHandler, WKUIDelegate {
    var window: NSWindow!
    var webView: WKWebView!
    var settingsWindow: NSWindow?
    var settingsWebView: WKWebView?
    var server: Process?
    var attempts = 0
    let dragArea = WindowDragArea()
    var headerHeight: NSLayoutConstraint!
    let baseURL = URL(string: "http://127.0.0.1:8908/")!

    func applicationDidFinishLaunching(_ notification: Notification) {
        NSApp.setActivationPolicy(.regular)
        if let iconURL = Bundle.main.url(forResource: "AppIcon", withExtension: "icns"), let image = NSImage(contentsOf: iconURL) {
            NSApp.applicationIconImage = image
        }
        let configuration = WKWebViewConfiguration()
        configuration.userContentController.add(self, name: "kerbal")
        configuration.userContentController.addUserScript(WKUserScript(source: """
            document.documentElement.classList.add('native-app');
            let headerLayoutFrame = 0;
            const syncNativeHeader = () => {
                const header = document.querySelector('.toolbar');
                if (!header) return;
                const height = header.getBoundingClientRect().bottom;
                const excluded = [...document.querySelectorAll('.toolbar button,.toolbar a,.window-header button,.window-header a')]
                    .map(element => element.getBoundingClientRect())
                    .filter(rect => rect.width > 0 && rect.height > 0 && rect.top < height && rect.bottom > 0)
                    .map(rect => ({x: rect.left - 4, y: rect.top - 4, width: rect.width + 8, height: rect.height + 8}));
                window.webkit.messageHandlers.kerbal.postMessage({command: 'headerLayout', height, excluded,
                    enabled: !document.querySelector('.overlay:not([hidden]),#app.sidebar-open')});
            };
            const queueNativeHeader = () => {
                if (!headerLayoutFrame) headerLayoutFrame = requestAnimationFrame(() => { headerLayoutFrame = 0; syncNativeHeader(); });
            };
            new MutationObserver(queueNativeHeader).observe(document.body, {
                childList: true, subtree: true, attributes: true, attributeFilter: ['hidden', 'class']
            });
            const header = document.querySelector('.toolbar');
            if (header) new ResizeObserver(queueNativeHeader).observe(header);
            window.addEventListener('resize', queueNativeHeader);
            window.addEventListener('load', queueNativeHeader);
            document.fonts?.ready.then(queueNativeHeader);
            queueNativeHeader();
            const syncWindowTheme = () => window.webkit.messageHandlers.kerbal.postMessage({
                command: 'appearance', theme: document.documentElement.dataset.theme
            });
            new MutationObserver(syncWindowTheme).observe(document.documentElement, {
                attributes: true, attributeFilter: ['data-theme']
            });
            syncWindowTheme();
            """, injectionTime: .atDocumentEnd, forMainFrameOnly: true))
        webView = VectorWebView(frame: .zero, configuration: configuration)
        webView.navigationDelegate = self
        webView.uiDelegate = self
        webView.setValue(false, forKey: "drawsBackground")
        window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1440, height: 940), styleMask: [.titled, .closable, .miniaturizable, .resizable, .fullSizeContentView], backing: .buffered, defer: false)
        window.title = "Vector"
        window.delegate = self
        window.titleVisibility = .hidden
        window.titlebarAppearsTransparent = true
        window.titlebarSeparatorStyle = .none
        window.minSize = NSSize(width: 900, height: 640)
        window.backgroundColor = NSColor(srgbRed: 36.0/255, green: 36.0/255, blue: 38.0/255, alpha: 1)
        let content = NSView()
        dragArea.setAccessibilityElement(false)
        window.contentView = content
        content.addSubview(webView)
        content.addSubview(dragArea)
        webView.translatesAutoresizingMaskIntoConstraints = false
        dragArea.translatesAutoresizingMaskIntoConstraints = false
        headerHeight = dragArea.heightAnchor.constraint(equalToConstant: 60)
        NSLayoutConstraint.activate([
            dragArea.topAnchor.constraint(equalTo: content.topAnchor),
            dragArea.leadingAnchor.constraint(equalTo: content.leadingAnchor),
            dragArea.trailingAnchor.constraint(equalTo: content.trailingAnchor),
            headerHeight,
            webView.topAnchor.constraint(equalTo: content.topAnchor),
            webView.leadingAnchor.constraint(equalTo: content.leadingAnchor),
            webView.trailingAnchor.constraint(equalTo: content.trailingAnchor),
            webView.bottomAnchor.constraint(equalTo: content.bottomAnchor)
        ])
        window.center()
        window.makeKeyAndOrderFront(nil)
        centerWindowControls()
        NSApp.activate(ignoringOtherApps: true)
        let mainMenu = NSMenu()
        let appMenuItem = NSMenuItem(); mainMenu.addItem(appMenuItem)
        let appMenu = NSMenu(); appMenuItem.submenu = appMenu
        appMenu.addItem(withTitle: "About Vector", action: #selector(NSApplication.orderFrontStandardAboutPanel(_:)), keyEquivalent: "")
        let settingsItem = appMenu.addItem(withTitle: "Settings…", action: #selector(openSettings), keyEquivalent: ",")
        settingsItem.target = self
        appMenu.addItem(.separator())
        appMenu.addItem(withTitle: "Quit Vector", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        let editItem = NSMenuItem(); mainMenu.addItem(editItem)
        let edit = NSMenu(title: "Edit"); editItem.submenu = edit
        for (name, selector, key) in [("Undo", "undo:", "z"), ("Cut", "cut:", "x"), ("Copy", "copy:", "c"), ("Paste", "paste:", "v"), ("Select All", "selectAll:", "a")] {
            edit.addItem(withTitle: name, action: Selector(selector), keyEquivalent: key)
        }
        NSApp.mainMenu = mainMenu
        checkServer(startIfNeeded: true)
    }

    func checkServer(startIfNeeded: Bool) {
        var request = URLRequest(url: baseURL.appendingPathComponent("api/health"))
        request.timeoutInterval = 2
        URLSession.shared.dataTask(with: request) { data, response, _ in
            let httpStatus = (response as? HTTPURLResponse)?.statusCode
            var managerName: String?
            if let data = data, let object = try? JSONSerialization.jsonObject(with: data), let dictionary = object as? [String: Any] {
                managerName = dictionary["name"] as? String
            }
            let valid = httpStatus == 200 && ["Vector", "Kerbal Manager"].contains(managerName ?? "")
            DispatchQueue.main.async {
                if valid { self.webView.load(URLRequest(url: self.baseURL)); return }
                if startIfNeeded { self.startServer() }
                self.attempts += 1
                if self.attempts < 30 {
                    DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) { self.checkServer(startIfNeeded: false) }
                } else { self.showError("The local manager could not start. Check ~/Library/Application Support/KerbalManager/server.log and ensure port 8908 is available.") }
            }
        }.resume()
    }

    func startServer() {
        guard let resources = Bundle.main.resourceURL,
              let runtime = NSDictionary(contentsOf: resources.appendingPathComponent("runtime.plist"))?["Python"] as? String else {
            showError("The application runtime is missing. Rebuild Vector."); return
        }
        let home = FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Library/Application Support/KerbalManager")
        do {
            try FileManager.default.createDirectory(at: home, withIntermediateDirectories: true)
            let logURL = home.appendingPathComponent("server.log")
            if !FileManager.default.fileExists(atPath: logURL.path) { FileManager.default.createFile(atPath: logURL.path, contents: nil) }
            let log = try FileHandle(forWritingTo: logURL); try log.seekToEnd()
            let process = Process()
            process.executableURL = URL(fileURLWithPath: runtime)
            process.arguments = ["-B", "-m", "kerbal", "--port", "8908"]
            process.currentDirectoryURL = resources
            process.environment = ProcessInfo.processInfo.environment.merging(["PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin", "PYTHONUNBUFFERED": "1"]) { _, new in new }
            process.standardOutput = log; process.standardError = log
            try process.run(); server = process
            try log.close()
        } catch { showError("Could not start the local manager: \(error.localizedDescription)") }
    }

    func showError(_ message: String) {
        let alert = NSAlert(); alert.messageText = "Vector needs attention"; alert.informativeText = message; alert.runModal()
    }

    @objc func openSettings() {
        if let settingsWindow {
            settingsWindow.makeKeyAndOrderFront(nil)
            return
        }
        let configuration = WKWebViewConfiguration()
        configuration.userContentController.add(self, name: "kerbal")
        configuration.userContentController.addUserScript(WKUserScript(source: """
            document.documentElement.classList.add('native-settings');
            const syncSettingsTheme = () => window.webkit.messageHandlers.kerbal.postMessage({
                command: 'appearance', theme: document.documentElement.dataset.theme
            });
            new MutationObserver(syncSettingsTheme).observe(document.documentElement, {
                attributes: true, attributeFilter: ['data-theme']
            });
            syncSettingsTheme();
            """, injectionTime: .atDocumentEnd, forMainFrameOnly: true))
        let view = VectorWebView(frame: .zero, configuration: configuration)
        view.navigationDelegate = self
        view.uiDelegate = self
        view.setValue(false, forKey: "drawsBackground")
        let panel = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 940, height: 720),
                             styleMask: [.titled, .closable, .resizable, .miniaturizable], backing: .buffered, defer: false)
        panel.title = "Vector Settings"
        panel.titlebarAppearsTransparent = true
        panel.titlebarSeparatorStyle = .none
        panel.minSize = NSSize(width: 600, height: 500)
        panel.isReleasedWhenClosed = false
        panel.delegate = self
        panel.contentView = view
        panel.appearance = window.appearance
        panel.backgroundColor = window.backgroundColor
        settingsWindow = panel
        settingsWebView = view
        panel.center()
        panel.makeKeyAndOrderFront(nil)
        view.load(URLRequest(url: baseURL.appending(queryItems: [URLQueryItem(name: "settings", value: "1")])))
    }

    func windowWillClose(_ notification: Notification) {
        guard let closing = notification.object as? NSWindow, closing === settingsWindow else { return }
        settingsWebView?.configuration.userContentController.removeScriptMessageHandler(forName: "kerbal")
        settingsWebView = nil
        settingsWindow = nil
    }
    // Keep AppKit's own controls and native actions; expand their titlebar container
    // so their centers can follow the same 60-point header as the web controls.
    func centerWindowControls() {
        guard let window, !window.styleMask.contains(.fullScreen),
              let close = window.standardWindowButton(.closeButton),
              let minimize = window.standardWindowButton(.miniaturizeButton),
              let zoom = window.standardWindowButton(.zoomButton),
              let container = close.superview?.superview else { return }
        let buttons = [close, minimize, zoom]
        let current = close.convert(NSPoint(x: close.bounds.midX, y: close.bounds.midY), to: nil)
        let next = minimize.convert(NSPoint(x: minimize.bounds.midX, y: minimize.bounds.midY), to: nil)
        let spacing = next.x - current.x
        let targetY = window.frame.height - 30
        let shift = targetY - current.y
        if abs(shift) > 0.25 {
            var frame = container.frame
            frame.origin.y += shift
            frame.size.height -= shift
            guard (20...120).contains(frame.height) else { return }
            container.frame = frame
        }
        for (index, button) in buttons.enumerated() {
            guard let parent = button.superview else { continue }
            let point = parent.convert(NSPoint(x: 16 + CGFloat(index) * spacing, y: targetY), from: nil)
            button.setFrameOrigin(NSPoint(x: point.x, y: point.y - button.frame.height / 2))
        }

    }
    func windowDidResize(_ notification: Notification) { DispatchQueue.main.async { self.centerWindowControls() } }
    func windowDidBecomeKey(_ notification: Notification) { DispatchQueue.main.async { self.centerWindowControls() } }
    func windowDidExitFullScreen(_ notification: Notification) { DispatchQueue.main.async { self.centerWindowControls() } }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }

    func userContentController(_ userContentController: WKUserContentController, didReceive message: WKScriptMessage) {
        guard message.frameInfo.isMainFrame, message.frameInfo.securityOrigin.host == "127.0.0.1", message.frameInfo.securityOrigin.port == 8908,
              let body = message.body as? [String: Any] else { return }
        let sourceView = message.webView
        let sourceWindow = sourceView?.window ?? window!
        if body["command"] as? String == "openSettings" { openSettings(); return }
        if body["command"] as? String == "closeSettings", sourceView === settingsWebView { settingsWindow?.performClose(nil); return }
        if body["command"] as? String == "appearance", let theme = body["theme"] as? String, ["dark", "light"].contains(theme) {
            sourceWindow.backgroundColor = theme == "dark" ? NSColor(srgbRed: 36.0/255, green: 36.0/255, blue: 38.0/255, alpha: 1) : .white
            sourceWindow.appearance = NSAppearance(named: theme == "dark" ? .darkAqua : .aqua)
            DispatchQueue.main.async { self.centerWindowControls() }
            return
        }
        if body["command"] as? String == "headerLayout", let height = body["height"] as? Double,
           height.isFinite, (40...160).contains(height), let rectangles = body["excluded"] as? [[String: Double]], rectangles.count <= 32 {
            guard sourceView === webView else { return }
            dragArea.excludedRects = rectangles.compactMap { rect in
                guard let x = rect["x"], let y = rect["y"], let width = rect["width"], let h = rect["height"],
                      [x, y, width, h].allSatisfy({ $0.isFinite }), width >= 0, h >= 0 else { return nil }
                return NSRect(x: x, y: y, width: width, height: h)
            }
            dragArea.isDraggingEnabled = body["enabled"] as? Bool == true
            if headerHeight.constant != height { headerHeight.constant = height }
            centerWindowControls()
            return
        }
        guard body["command"] as? String == "chooseInstallation" else { return }
        let panel = NSOpenPanel(); panel.canChooseFiles = false; panel.canChooseDirectories = true; panel.allowsMultipleSelection = false
        panel.message = "Choose the Kerbal Space Program folder containing GameData."
        panel.prompt = "Add installation"
        panel.beginSheetModal(for: sourceWindow) { result in
            guard result == .OK, let url = panel.url,
                  let json = try? JSONSerialization.data(withJSONObject: [url.path]),
                  let serialized = String(data: json, encoding: .utf8) else { return }
            sourceView?.evaluateJavaScript("window.dispatchEvent(new CustomEvent('kerbal-installation-selected',{detail:\(serialized)[0]}));")
        }
    }

    func webView(_ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = navigationAction.request.url else { decisionHandler(.cancel); return }
        if url.scheme == "http", url.host == "127.0.0.1", url.port == 8908 { decisionHandler(.allow); return }
        if ["steam://install/220200", "steam://gameproperties/220200/betas"].contains(url.absoluteString), navigationAction.navigationType == .linkActivated { NSWorkspace.shared.open(url) }
        if ["https", "http", "mailto"].contains(url.scheme ?? ""), navigationAction.navigationType == .linkActivated { NSWorkspace.shared.open(url) }
        decisionHandler(.cancel)
    }
    func webView(_ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration, for navigationAction: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
        if let url = navigationAction.request.url, ["https", "http", "mailto"].contains(url.scheme ?? "") { NSWorkspace.shared.open(url) }
        if let url = navigationAction.request.url, ["steam://install/220200", "steam://gameproperties/220200/betas"].contains(url.absoluteString) { NSWorkspace.shared.open(url) }
        return nil
    }
}

let application = NSApplication.shared
let delegate = AppDelegate()
application.delegate = delegate
application.run()
