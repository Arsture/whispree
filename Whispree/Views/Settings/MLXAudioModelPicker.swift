import AppKit
import SwiftUI
import UniformTypeIdentifiers

/// MLX Audio provider가 쓸 STT 모델 선택 — 레지스트리 모델 + 로컬 GGUF 파일
struct MLXAudioModelPicker: View {
    @EnvironmentObject var appState: AppState
    @EnvironmentObject var modelManager: ModelManager

    private var selectedId: String {
        appState.settings.mlxAudioModelId
    }

    var body: some View {
        LiquidSection("MLX Audio 모델") {
            VStack(spacing: 0) {
                ForEach(Array(MLXAudioModelSpec.supported.enumerated()), id: \.element.id) { index, spec in
                    if index > 0 { Divider() }
                    modelRow(
                        id: spec.id,
                        title: spec.displayName,
                        description: spec.description,
                        sizeBytes: spec.sizeBytes,
                        qualityScore: spec.qualityScore
                    )
                }

                // 레지스트리 밖의 모델(로컬 GGUF 등)이 선택돼 있으면 그대로 보여준다
                if MLXAudioModelSpec.find(selectedId) == nil {
                    Divider()
                    modelRow(
                        id: selectedId,
                        title: MLXAudioModelSpec.displayName(for: selectedId),
                        description: MLXAudioModelSpec.isLocalFile(selectedId)
                            ? selectedId
                            : MLXAudioModelSpec.description(for: selectedId),
                        sizeBytes: MLXAudioModelSpec.sizeBytes(for: selectedId),
                        qualityScore: 65
                    )
                }

                Divider()

                HStack {
                    Text("다른 앱이 받아둔 GGUF 모델(예: Fun-ASR)을 그대로 쓸 수 있습니다. 같은 폴더의 silero-vad*.gguf도 함께 사용합니다.")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                    Spacer()
                    Button("로컬 GGUF 파일 선택…", action: chooseLocalGGUF)
                        .controlSize(.small)
                }
                .padding(.vertical, 10)
            }
        }
    }

    private func modelRow(id: String, title: String, description: String, sizeBytes: Int64, qualityScore: Int) -> some View {
        let isSelected = id == selectedId
        let compat = ModelCompatibility.evaluate(modelSizeBytes: sizeBytes)
        return STTProviderRow(
            title: title,
            description: description,
            metrics: .local(
                size: MLXAudioModelSpec.sizeDescription(bytes: sizeBytes),
                ramPercent: compat.ramUsagePercent,
                tokPerSec: nil,
                qualityScore: qualityScore,
                grade: compat.grade
            ),
            isSelected: isSelected,
            state: isSelected
                ? appState.whisperModelState
                : (ModelManager.isModelCached(repoId: id) ? .ready : .notDownloaded),
            onSelect: {
                Task { await modelManager.selectMLXAudioModel(id) }
            }
        )
    }

    private func chooseLocalGGUF() {
        let panel = NSOpenPanel()
        panel.canChooseFiles = true
        panel.canChooseDirectories = false
        panel.allowsMultipleSelection = false
        if let gguf = UTType(filenameExtension: "gguf") {
            panel.allowedContentTypes = [gguf]
        }
        panel.message = "transcribe.cpp가 지원하는 STT GGUF 모델을 선택하세요."
        guard panel.runModal() == .OK, let url = panel.url else { return }
        Task { await modelManager.selectMLXAudioModel(url.path) }
    }
}
