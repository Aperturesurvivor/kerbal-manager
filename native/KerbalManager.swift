import Cocoa
import WebKit

final class WindowDragArea: NSView {
    override var mouseDownCanMoveWindow: Bool { true }
    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }
    override func mouseDown(with event: NSEvent) {
        window?.performDrag(with: event)
    }
    override func resetCursorRects() {
        addCursorRect(bounds, cursor: .openHand)
    }
}

final class AppDelegate: NSObject, NSApplicationDelegate, WKNavigationDelegate, WKScriptMessageHandler, WKUIDelegate, WKDownloadDelegate {
    var window: NSWindow!
    var webView: WKWebView!
    var server: Process?
    var attempts = 0
    var downloads: [WKDownload] = []
    let baseURL = URL(string: "http://127.0.0.1:8908/")!

    func applicationDidFinishLaunching(_ notification: Notification) {
        NSApp.setActivationPolicy(.regular)
        if let iconURL = Bundle.main.url(forResource: "AppIcon", withExtension: "icns"), let image = NSImage(contentsOf: iconURL) {
            NSApp.applicationIconImage = image
        }
        let configuration = WKWebViewConfiguration()
        configuration.userContentController.add(self, name: "kerbal")
        configuration.userContentController.addUserScript(WKUserScript(source: """
            const syncWindowTheme = () => window.webkit.messageHandlers.kerbal.postMessage({
                command: 'appearance', theme: document.documentElement.dataset.theme
            });
            new MutationObserver(syncWindowTheme).observe(document.documentElement, {
                attributes: true, attributeFilter: ['data-theme']
            });
            syncWindowTheme();
            """, injectionTime: .atDocumentEnd, forMainFrameOnly: true))
        webView = WKWebView(frame: .zero, configuration: configuration)
        webView.navigationDelegate = self
        webView.uiDelegate = self
        webView.setValue(false, forKey: "drawsBackground")
        window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1440, height: 940), styleMask: [.titled, .closable, .miniaturizable, .resizable, .fullSizeContentView], backing: .buffered, defer: false)
        window.title = "Kerbal Manager"
        window.titleVisibility = .hidden
        window.titlebarAppearsTransparent = true
        window.titlebarSeparatorStyle = .none
        window.minSize = NSSize(width: 900, height: 640)
        window.backgroundColor = .black
        let content = NSView()
        let dragArea = WindowDragArea()
        dragArea.setAccessibilityElement(true)
        dragArea.setAccessibilityRole(.group)
        dragArea.setAccessibilityLabel("Drag window")
        dragArea.setAccessibilityHelp("Drag this top strip to move Kerbal Manager.")
        window.contentView = content
        content.addSubview(webView)
        content.addSubview(dragArea)
        webView.translatesAutoresizingMaskIntoConstraints = false
        dragArea.translatesAutoresizingMaskIntoConstraints = false
        NSLayoutConstraint.activate([
            dragArea.topAnchor.constraint(equalTo: content.topAnchor),
            dragArea.leadingAnchor.constraint(equalTo: content.leadingAnchor),
            dragArea.trailingAnchor.constraint(equalTo: content.trailingAnchor),
            dragArea.heightAnchor.constraint(equalToConstant: 40),
            webView.topAnchor.constraint(equalTo: dragArea.bottomAnchor),
            webView.leadingAnchor.constraint(equalTo: content.leadingAnchor),
            webView.trailingAnchor.constraint(equalTo: content.trailingAnchor),
            webView.bottomAnchor.constraint(equalTo: content.bottomAnchor)
        ])
        window.center()
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
        let mainMenu = NSMenu()
        let appMenuItem = NSMenuItem(); mainMenu.addItem(appMenuItem)
        let appMenu = NSMenu(); appMenuItem.submenu = appMenu
        appMenu.addItem(withTitle: "About Kerbal Manager", action: #selector(NSApplication.orderFrontStandardAboutPanel(_:)), keyEquivalent: "")
        appMenu.addItem(.separator())
        appMenu.addItem(withTitle: "Quit Kerbal Manager", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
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
            let valid = httpStatus == 200 && managerName == "Kerbal Manager"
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
            showError("The application runtime is missing. Rebuild Kerbal Manager."); return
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
        let alert = NSAlert(); alert.messageText = "Kerbal Manager needs attention"; alert.informativeText = message; alert.runModal()
    }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }

    func userContentController(_ userContentController: WKUserContentController, didReceive message: WKScriptMessage) {
        guard message.frameInfo.isMainFrame, message.frameInfo.securityOrigin.host == "127.0.0.1", message.frameInfo.securityOrigin.port == 8908,
              let body = message.body as? [String: Any] else { return }
        if body["command"] as? String == "appearance", let theme = body["theme"] as? String, ["dark", "light"].contains(theme) {
            window.backgroundColor = theme == "dark" ? .black : .white
            window.appearance = NSAppearance(named: theme == "dark" ? .darkAqua : .aqua)
            return
        }
        guard body["command"] as? String == "chooseInstallation" else { return }
        let panel = NSOpenPanel(); panel.canChooseFiles = false; panel.canChooseDirectories = true; panel.allowsMultipleSelection = false
        panel.message = "Choose the Kerbal Space Program folder containing GameData."
        panel.prompt = "Add installation"
        panel.beginSheetModal(for: window) { result in
            guard result == .OK, let url = panel.url,
                  let json = try? JSONSerialization.data(withJSONObject: [url.path]),
                  let serialized = String(data: json, encoding: .utf8) else { return }
            self.webView.evaluateJavaScript("window.dispatchEvent(new CustomEvent('kerbal-installation-selected',{detail:\(serialized)[0]}));")
        }
    }

    func webView(_ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = navigationAction.request.url else { decisionHandler(.cancel); return }
        if url.scheme == "http", url.host == "127.0.0.1", url.port == 8908 {
            decisionHandler(navigationAction.shouldPerformDownload && url.path == "/api/studio/export" ? .download : .allow); return
        }
        if url.scheme == "https", navigationAction.navigationType == .linkActivated { NSWorkspace.shared.open(url) }
        decisionHandler(.cancel)
    }
    func webView(_ webView: WKWebView, decidePolicyFor navigationResponse: WKNavigationResponse, decisionHandler: @escaping (WKNavigationResponsePolicy) -> Void) {
        if let url = navigationResponse.response.url, url.host == "127.0.0.1", url.port == 8908, url.path == "/api/studio/export" {
            decisionHandler(.download)
        } else { decisionHandler(navigationResponse.canShowMIMEType ? .allow : .cancel) }
    }
    func webView(_ webView: WKWebView, navigationAction: WKNavigationAction, didBecome download: WKDownload) {
        downloads.append(download); download.delegate = self
    }
    func webView(_ webView: WKWebView, navigationResponse: WKNavigationResponse, didBecome download: WKDownload) {
        downloads.append(download); download.delegate = self
    }
    func download(_ download: WKDownload, decideDestinationUsing response: URLResponse, suggestedFilename: String, completionHandler: @escaping (URL?) -> Void) {
        guard let url = response.url, url.host == "127.0.0.1", url.port == 8908, url.path == "/api/studio/export" else { completionHandler(nil); return }
        let panel = NSSavePanel(); panel.title = "Export craft"; panel.prompt = "Export"
        panel.nameFieldStringValue = "Kerbal Studio.craft"
        panel.beginSheetModal(for: window) { result in completionHandler(result == .OK ? panel.url : nil) }
    }
    func downloadDidFinish(_ download: WKDownload) { downloads.removeAll { $0 === download } }
    func download(_ download: WKDownload, didFailWithError error: Error, resumeData: Data?) {
        downloads.removeAll { $0 === download }
        if (error as NSError).code != NSURLErrorCancelled { showError("Craft export could not finish: \(error.localizedDescription)") }
    }
    func webView(_ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration, for navigationAction: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
        if let url = navigationAction.request.url, url.scheme == "https" { NSWorkspace.shared.open(url) }
        return nil
    }
}

let application = NSApplication.shared
let delegate = AppDelegate()
application.delegate = delegate
application.run()
