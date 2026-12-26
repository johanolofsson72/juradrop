// Spec 049 — drives the real JuraDrop window for tests/live/run_live.py.
//
//   axdriver dump  <pid>                       one JSON object per element
//   axdriver press <pid> <label> [nth]         AXPress, no pointer involved
//   axdriver type  <pid> <label> <text>        set a text field's value
//   axdriver key   <pid> <keycode> [cmd]       key event sent to that process
//   axdriver drag  <x> <y> <holdMs> <drops> <gapMs> <file>...   real pointer drag
//
// Needs the Accessibility permission for the terminal that runs it.

import AppKit
import ApplicationServices

func fail(_ message: String) -> Never {
    FileHandle.standardError.write((message + "\n").data(using: .utf8)!)
    exit(1)
}

func attribute(_ element: AXUIElement, _ name: String) -> AnyObject? {
    var value: AnyObject?
    return AXUIElementCopyAttributeValue(element, name as CFString, &value) == .success ? value : nil
}

func text(_ value: AnyObject?) -> String {
    if let string = value as? String { return string }
    if let number = value as? NSNumber { return number.stringValue }
    return ""
}

struct Node {
    let element: AXUIElement
    let role, title, value, label, help: String
    let enabled: Bool
    let frame: CGRect
    let depth: Int

    var name: String { !label.isEmpty ? label : title }

    var json: String {
        let object: [String: Any] = [
            "role": role, "title": title, "value": value, "label": label, "help": help,
            "enabled": enabled, "depth": depth,
            "x": frame.minX, "y": frame.minY, "w": frame.width, "h": frame.height,
        ]
        return String(data: try! JSONSerialization.data(withJSONObject: object), encoding: .utf8)!
    }
}

func frame(of element: AXUIElement) -> CGRect {
    var origin = CGPoint.zero
    var size = CGSize.zero
    if let value = attribute(element, kAXPositionAttribute) {
        AXValueGetValue(value as! AXValue, .cgPoint, &origin)
    }
    if let value = attribute(element, kAXSizeAttribute) {
        AXValueGetValue(value as! AXValue, .cgSize, &size)
    }
    return CGRect(origin: origin, size: size)
}

func walk(_ element: AXUIElement, depth: Int = 0, into nodes: inout [Node]) {
    let role = text(attribute(element, kAXRoleAttribute))
    if role == "AXMenuBar" { return }
    nodes.append(Node(
        element: element, role: role,
        title: text(attribute(element, kAXTitleAttribute)),
        value: text(attribute(element, kAXValueAttribute)),
        label: text(attribute(element, kAXDescriptionAttribute)),
        help: text(attribute(element, kAXHelpAttribute)),
        enabled: (attribute(element, kAXEnabledAttribute) as? Bool) ?? true,
        frame: frame(of: element), depth: depth))
    for child in (attribute(element, kAXChildrenAttribute) as? [AXUIElement]) ?? [] {
        walk(child, depth: depth + 1, into: &nodes)
    }
}

func tree(_ pid: pid_t) -> [Node] {
    let app = AXUIElementCreateApplication(pid)
    AXUIElementSetMessagingTimeout(app, 5)
    var nodes: [Node] = []
    walk(app, into: &nodes)
    return nodes
}

/// A window with one view that starts a real file drag; pointer events then
/// carry the files to the target, exactly as a drag from Finder would.
final class DragView: NSView, NSDraggingSource {
    var files: [URL] = []

    override func draw(_ dirtyRect: NSRect) {
        NSColor.systemBlue.setFill()
        dirtyRect.fill()
    }

    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }

    override func mouseDown(with event: NSEvent) {
        let items = files.map { url -> NSDraggingItem in
            let item = NSDraggingItem(pasteboardWriter: url as NSURL)
            item.setDraggingFrame(bounds, contents: NSWorkspace.shared.icon(forFile: url.path))
            return item
        }
        beginDraggingSession(with: items, event: event, source: self)
    }

    func draggingSession(_ session: NSDraggingSession,
                         sourceOperationMaskFor context: NSDraggingContext) -> NSDragOperation { .copy }
}

func post(_ type: CGEventType, _ point: CGPoint) {
    CGEvent(mouseEventSource: nil, mouseType: type, mouseCursorPosition: point, mouseButton: .left)?
        .post(tap: .cghidEventTap)
}

func drag(to target: CGPoint, holdMs: Int, drops: Int, gapMs: Int, files: [URL]) {
    let app = NSApplication.shared
    app.setActivationPolicy(.accessory)
    let screen = NSScreen.screens[0].frame
    let window = NSWindow(contentRect: NSRect(x: 8, y: 8, width: 60, height: 60),
                          styleMask: .borderless, backing: .buffered, defer: false)
    let view = DragView(frame: NSRect(x: 0, y: 0, width: 60, height: 60))
    view.files = files
    window.contentView = view
    window.level = .screenSaver
    window.orderFrontRegardless()
    let start = CGPoint(x: 38, y: screen.height - 38)
    let original = CGEvent(source: nil)?.location ?? .zero

    Thread.detachNewThread {
        Thread.sleep(forTimeInterval: 0.4)
        for index in 0..<drops {
            if index > 0 { Thread.sleep(forTimeInterval: Double(gapMs) / 1000) }
            post(.mouseMoved, start)
            Thread.sleep(forTimeInterval: 0.05)
            post(.leftMouseDown, start)
            Thread.sleep(forTimeInterval: 0.12)
            let steps = 12
            for step in 1...steps {
                let part = CGFloat(step) / CGFloat(steps)
                post(.leftMouseDragged, CGPoint(x: start.x + (target.x - start.x) * part,
                                                y: start.y + (target.y - start.y) * part))
                Thread.sleep(forTimeInterval: 0.012)
            }
            let until = Date().addingTimeInterval(Double(holdMs) / 1000)
            var nudge: CGFloat = 0
            repeat {
                nudge = nudge == 0 ? 1 : 0
                post(.leftMouseDragged, CGPoint(x: target.x + nudge, y: target.y))
                Thread.sleep(forTimeInterval: 0.03)
            } while Date() < until
            post(.leftMouseUp, target)
        }
        Thread.sleep(forTimeInterval: 0.3)
        post(.mouseMoved, original)
        exit(0)
    }
    app.run()
}

let args = CommandLine.arguments
guard args.count >= 3 else { fail("usage: axdriver dump|press|type|key|drag ...") }
guard AXIsProcessTrusted() else { fail("Accessibility permission missing for this terminal") }

switch args[1] {
case "dump":
    for node in tree(pid_t(args[2])!) { print(node.json) }
case "press":
    let nth = args.count > 4 ? Int(args[4])! : 0
    let matches = tree(pid_t(args[2])!).filter {
        ["AXButton", "AXRadioButton", "AXCheckBox", "AXLink", "AXSwitch"].contains($0.role) && $0.name == args[3]
    }
    guard matches.count > nth else { fail("no control named '\(args[3])' (#\(nth))") }
    guard matches[nth].enabled else { fail("control '\(args[3])' is disabled") }
    let result = AXUIElementPerformAction(matches[nth].element, kAXPressAction as CFString)
    guard result == .success else { fail("press failed: \(result.rawValue)") }
case "type":
    guard let field = tree(pid_t(args[2])!).first(where: { $0.role == "AXTextField" && $0.name == args[3] })
    else { fail("no text field named '\(args[3])'") }
    AXUIElementSetAttributeValue(field.element, kAXFocusedAttribute as CFString, kCFBooleanTrue)
    AXUIElementSetAttributeValue(field.element, kAXValueAttribute as CFString, args[4] as CFString)
case "key":
    for down in [true, false] {
        let event = CGEvent(keyboardEventSource: nil, virtualKey: CGKeyCode(args[3])!, keyDown: down)!
        if args.count > 4 { event.flags = .maskCommand }
        event.postToPid(pid_t(args[2])!)
    }
case "drag":
    let files = args.dropFirst(7).map { URL(fileURLWithPath: $0) }
    drag(to: CGPoint(x: Double(args[2])!, y: Double(args[3])!), holdMs: Int(args[4])!,
         drops: Int(args[5])!, gapMs: Int(args[6])!, files: Array(files))
default:
    fail("unknown command \(args[1])")
}
