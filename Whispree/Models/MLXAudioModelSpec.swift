import Foundation

/// MLX Audio STT 모델 레지스트리.
/// `AppSettings.mlxAudioModelId`(= mlx-worker의 `load` 대상)는 세 형식 중 하나:
/// - `org/repo` — mlx-audio 모델 (HuggingFace repo)
/// - `org/repo/file.gguf` — HuggingFace repo 안의 GGUF 파일. worker가 transcribe.cpp로 실행
/// - `/abs/path/file.gguf` — 로컬 GGUF 파일. worker가 transcribe.cpp로 실행 (다운로드/삭제 대상 아님)
struct MLXAudioModelSpec: Identifiable, Hashable {
    let id: String
    let displayName: String
    let description: String
    let sizeBytes: Int64
    let qualityScore: Int

    var sizeDescription: String {
        Self.sizeDescription(bytes: sizeBytes)
    }

    static let defaultId = "mlx-community/Qwen3-ASR-1.7B-8bit"
    static let funASRMLTNanoId = "handy-computer/Fun-ASR-MLT-Nano-2512-gguf/Fun-ASR-MLT-Nano-2512-Q8_0.gguf"

    static let supported: [MLXAudioModelSpec] = [
        MLXAudioModelSpec(
            id: defaultId,
            displayName: "Qwen3-ASR-1.7B-8bit",
            description: "mlx-audio, 한중일영",
            sizeBytes: 1_000_000_000,
            qualityScore: 65
        ),
        MLXAudioModelSpec(
            id: funASRMLTNanoId,
            displayName: "Fun-ASR-MLT-Nano (Q8_0)",
            description: "transcribe.cpp GGUF, 31개 언어(스페인어·프랑스어·독일어 제외) · 무음 구간 분할(Silero VAD)",
            sizeBytes: 891_271_392,
            // 품질 미측정 — Qwen3-ASR과 같은 등급으로 표기
            qualityScore: 65
        )
    ]

    static func find(_ modelId: String) -> MLXAudioModelSpec? {
        supported.first { $0.id == modelId }
    }

    static func isGGUF(_ modelId: String) -> Bool {
        modelId.lowercased().hasSuffix(".gguf")
    }

    static func isLocalFile(_ modelId: String) -> Bool {
        modelId.hasPrefix("/")
    }

    /// HF GGUF id(`org/repo/file.gguf`)를 repo와 파일명으로 분리. 다른 형식이면 nil
    static func hfGGUFComponents(_ modelId: String) -> (repoId: String, filename: String)? {
        guard isGGUF(modelId), !isLocalFile(modelId) else { return nil }
        let parts = modelId.split(separator: "/", maxSplits: 2, omittingEmptySubsequences: false)
        guard parts.count == 3, parts.allSatisfy({ !$0.isEmpty }) else { return nil }
        return ("\(parts[0])/\(parts[1])", String(parts[2]))
    }

    static func displayName(for modelId: String) -> String {
        if let spec = find(modelId) { return spec.displayName }
        if isLocalFile(modelId) {
            let name = (modelId as NSString).lastPathComponent
            return ((name as NSString).deletingPathExtension) + " (로컬)"
        }
        return (modelId as NSString).lastPathComponent
    }

    /// 기록·내보내기용 id. 로컬 파일은 사용자 이름이 든 절대 경로 대신 파일명만 남긴다
    static func recordedId(for modelId: String) -> String {
        isLocalFile(modelId) ? (modelId as NSString).lastPathComponent : modelId
    }

    static func description(for modelId: String) -> String {
        if let spec = find(modelId) { return spec.description }
        if isLocalFile(modelId) { return "로컬 GGUF 파일, transcribe.cpp" }
        return isGGUF(modelId) ? "GGUF, transcribe.cpp" : "mlx-audio"
    }

    static func sizeBytes(for modelId: String) -> Int64 {
        if let spec = find(modelId) { return spec.sizeBytes }
        if isLocalFile(modelId),
           let size = (try? FileManager.default.attributesOfItem(atPath: modelId))?[.size] as? NSNumber
        {
            return size.int64Value
        }
        return 1_000_000_000
    }

    static func sizeDescription(bytes: Int64) -> String {
        let gb = Double(bytes) / 1_000_000_000
        if gb < 1 {
            return String(format: "~%d MB", Int(gb * 1000))
        }
        return String(format: "~%.1f GB", gb)
    }
}
