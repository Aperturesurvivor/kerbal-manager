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
    var server: Process?
    var attempts = 0
    let dragArea = WindowDragArea()
    var headerHeight: NSLayoutConstraint!
    var port = Int(ProcessInfo.processInfo.environment["VECTOR_PORT"] ?? "8908") ?? 8908
    var portFallbacks = 0
    var baseURL: URL { URL(string: "http://127.0.0.1:\(port)/")! }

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
            var managerBuild: String?
            if let data = data, let object = try? JSONSerialization.jsonObject(with: data), let dictionary = object as? [String: Any] {
                managerName = dictionary["name"] as? String
                managerBuild = dictionary["build"] as? String
            }
            let valid = httpStatus == 200 && ["Vector", "Kerbal Manager"].contains(managerName ?? "")
            DispatchQueue.main.async {
                let expectedBuild = Bundle.main.infoDictionary?["CFBundleVersion"] as? String
                // An old development service must not silently supply the backend
                // for a newly installed build. Leave it alone and use another port.
                if httpStatus != nil && (!valid || managerBuild != expectedBuild), self.server == nil, self.portFallbacks < 12 {
                    self.port += 1; self.portFallbacks += 1
                    self.checkServer(startIfNeeded: true); return
                }
                if valid { self.webView.load(URLRequest(url: self.baseURL)); return }
                if startIfNeeded { self.startServer() }
                self.attempts += 1
                if self.attempts < 30 {
                    DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) { self.checkServer(startIfNeeded: false) }
                } else { self.showError("The local manager could not start. Check ~/Library/Application Support/KerbalManager/server.log and ensure port \(self.port) is available.") }
            }
        }.resume()
    }

    func startServer() {
        guard let resources = Bundle.main.resourceURL,
              let settings = NSDictionary(contentsOf: resources.appendingPathComponent("runtime.plist")) else {
            showError("The application runtime is missing. Rebuild Vector."); return
        }
        let executable: URL
        if let relative = settings["PythonRelative"] as? String {
            executable = resources.appendingPathComponent(relative).standardizedFileURL
            guard executable.path.hasPrefix(resources.path + "/") else { showError("The bundled runtime path is invalid."); return }
        } else if let path = settings["Python"] as? String { executable = URL(fileURLWithPath: path) }
        else { showError("The application runtime is missing."); return }
        guard FileManager.default.isExecutableFile(atPath: executable.path) else { showError("The bundled Python runtime is unavailable. Reinstall Vector."); return }
        let home = ProcessInfo.processInfo.environment["KERBAL_MANAGER_HOME"].map { URL(fileURLWithPath: $0) }
            ?? FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Library/Application Support/KerbalManager")
        do {
            try FileManager.default.createDirectory(at: home, withIntermediateDirectories: true)
            let logURL = home.appendingPathComponent("server.log")
            if !FileManager.default.fileExists(atPath: logURL.path) { FileManager.default.createFile(atPath: logURL.path, contents: nil) }
            let log = try FileHandle(forWritingTo: logURL); try log.seekToEnd()
            let process = Process()
            process.executableURL = executable
            process.arguments = ["-I", "-B", resources.appendingPathComponent("bootstrap.py").path, "--port", String(port)]
            process.currentDirectoryURL = resources
            var environment = ProcessInfo.processInfo.environment
            for key in Array(environment.keys) where key.hasPrefix("PYTHON") || key.hasPrefix("DYLD_") { environment.removeValue(forKey: key) }
            environment["PATH"] = "/usr/bin:/bin:/usr/sbin:/sbin"
            let ckan = resources.appendingPathComponent("CKAN/CKAN-CmdLine")
            if FileManager.default.isExecutableFile(atPath: ckan.path) {
                environment["KERBAL_CKAN"] = ckan.path
                process.arguments?.append("--initialize-catalog")
            }
            environment["VECTOR_BUILD"] = Bundle.main.infoDictionary?["CFBundleVersion"] as? String
            process.environment = environment
            process.standardOutput = log; process.standardError = log
            try process.run(); server = process
            try log.close()
        } catch { showError("Could not start the local manager: \(error.localizedDescription)") }
    }

    func showError(_ message: String) {
        let alert = NSAlert(); alert.messageText = "Vector needs attention"; alert.informativeText = message; alert.runModal()
    }

    @objc func openSettings() {
        window.makeKeyAndOrderFront(nil)
        webView.evaluateJavaScript("typeof settings === 'function' && settings()")
    }

    // Set absolute geometry. Repeated resize callbacks must not accumulate an
    // offset derived from controls AppKit may already have repositioned.
    func centerWindowControls() {
        guard let window, !window.styleMask.contains(.fullScreen),
              let close = window.standardWindowButton(.closeButton),
              let minimize = window.standardWindowButton(.miniaturizeButton),
              let zoom = window.standardWindowButton(.zoomButton),
              let container = close.superview?.superview else { return }
        let buttons = [close, minimize, zoom]
        let targetY = window.frame.height - 30
        if let parent = container.superview {
            let target = parent.convert(NSRect(x: 0, y: window.frame.height - 60,
                                              width: window.frame.width, height: 60), from: nil)
            if container.frame != target { container.frame = target }
        }
        for (index, button) in buttons.enumerated() {
            guard let parent = button.superview else { continue }
            let point = parent.convert(NSPoint(x: 16 + CGFloat(index) * 20, y: targetY), from: nil)
            button.setFrameOrigin(NSPoint(x: point.x, y: point.y - button.frame.height / 2))
        }

    }
    func windowDidResize(_ notification: Notification) { centerWindowControls() }
    func windowDidEndLiveResize(_ notification: Notification) { centerWindowControls() }
    func windowDidBecomeKey(_ notification: Notification) { DispatchQueue.main.async { self.centerWindowControls() } }
    func windowDidExitFullScreen(_ notification: Notification) { DispatchQueue.main.async { self.centerWindowControls() } }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }

    func userContentController(_ userContentController: WKUserContentController, didReceive message: WKScriptMessage) {
        guard message.frameInfo.isMainFrame, message.frameInfo.securityOrigin.host == "127.0.0.1", message.frameInfo.securityOrigin.port == port,
              let body = message.body as? [String: Any] else { return }
        let sourceView = message.webView
        let sourceWindow = sourceView?.window ?? window!
        if body["command"] as? String == "openSettings" { openSettings(); return }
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
        if url.scheme == "http", url.host == "127.0.0.1", url.port == port { decisionHandler(.allow); return }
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
