import Foundation
import Vision
import AppKit
// faces <file>... -> JSON lines {f, faces:[[x,y,w,h,yaw]]} normalized, top-left origin
for path in CommandLine.arguments.dropFirst() {
    guard let img = NSImage(contentsOf: URL(fileURLWithPath: path))?.cgImage(forProposedRect: nil, context: nil, hints: nil) else { continue }
    let r = VNDetectFaceRectanglesRequest(); r.revision = VNDetectFaceRectanglesRequestRevision3
    try? VNImageRequestHandler(cgImage: img).perform([r])
    let fs: [[Double]] = (r.results ?? []).map { o in
        let b = o.boundingBox
        return [Double(b.minX), Double(1 - b.maxY), Double(b.width), Double(b.height), o.yaw?.doubleValue ?? 9]
    }
    print(String(data: try! JSONSerialization.data(withJSONObject: ["f": path, "faces": fs]), encoding: .utf8)!)
}
