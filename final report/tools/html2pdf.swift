// html2pdf.swift - prints an HTML file to a paged PDF with macOS WebKit (no extra installs).
//
//   swift tools/html2pdf.swift final/Bopardikar_Final_Report.html final/Bopardikar_Final_Report.pdf
import AppKit
import WebKit

let args = CommandLine.arguments
let src = URL(fileURLWithPath: args[1]).absoluteURL
let dst = URL(fileURLWithPath: args[2]).absoluteURL

final class Printer: NSObject, WKNavigationDelegate {
    let web = WKWebView(frame: NSRect(x: 0, y: 0, width: 816, height: 1056))
    func start() {
        web.navigationDelegate = self
        web.loadFileURL(src, allowingReadAccessTo: src.deletingLastPathComponent())
    }
    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.0) { self.printIt() }
    }
    func printIt() {
        let info = NSPrintInfo.shared.copy() as! NSPrintInfo
        info.paperSize = NSSize(width: 612, height: 792)            // US letter, points
        info.topMargin = 54; info.bottomMargin = 54
        info.leftMargin = 54; info.rightMargin = 54
        info.horizontalPagination = .fit
        info.verticalPagination = .automatic
        info.jobDisposition = .save
        info.dictionary()[NSPrintInfo.AttributeKey.jobSavingURL] = dst
        let op = web.printOperation(with: info)
        op.showsPrintPanel = false
        op.showsProgressPanel = false
        op.view?.frame = NSRect(x: 0, y: 0, width: 504, height: 720)
        op.runModal(for: NSWindow(), delegate: self, didRun: #selector(done), contextInfo: nil)
    }
    @objc func done() { print("wrote \(dst.path)"); exit(0) }
}

let app = NSApplication.shared
let p = Printer()
p.start()
DispatchQueue.main.asyncAfter(deadline: .now() + 60) { print("timeout"); exit(1) }
app.run()
