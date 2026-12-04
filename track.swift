import Foundation
import Vision
import AppKit
// usage: track <dir> -> JSON lines: frame, human box, face box (normalized, origin top-left)
let dir = CommandLine.arguments[1]
let files = try! FileManager.default.contentsOfDirectory(atPath: dir).filter { $0.hasSuffix(".jpg") }.sorted()
func tl(_ r: CGRect) -> [Double] { [Double(r.minX), Double(1 - r.maxY), Double(r.width), Double(r.height)] }
for f in files {
    let url = URL(fileURLWithPath: dir + "/" + f)
    guard let img = NSImage(contentsOf: url)?.cgImage(forProposedRect: nil, context: nil, hints: nil) else { continue }
    let h = VNDetectHumanRectanglesRequest(); h.upperBodyOnly = false
    let fc = VNDetectFaceRectanglesRequest()
    try? VNImageRequestHandler(cgImage: img).perform([h, fc])
    let hb = (h.results ?? []).max { $0.boundingBox.height < $1.boundingBox.height }
    let fb = (fc.results ?? []).max { $0.boundingBox.height < $1.boundingBox.height }
    var o: [String: Any] = ["f": f]
    if let hb = hb { o["h"] = tl(hb.boundingBox); o["hc"] = hb.confidence }
    if let fb = fb { o["face"] = tl(fb.boundingBox); o["fc"] = fb.confidence; if let y = fb.yaw { o["yaw"] = y.doubleValue } }
    print(String(data: try! JSONSerialization.data(withJSONObject: o), encoding: .utf8)!)
}
