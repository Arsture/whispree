import XCTest
@testable import Whispree

final class MLXAudioModelSpecTests: XCTestCase {

    // MARK: - Model ID formats

    func testHFGGUFComponents() {
        let parts = MLXAudioModelSpec.hfGGUFComponents(MLXAudioModelSpec.funASRMLTNanoId)
        XCTAssertEqual(parts?.repoId, "handy-computer/Fun-ASR-MLT-Nano-2512-gguf")
        XCTAssertEqual(parts?.filename, "Fun-ASR-MLT-Nano-2512-Q8_0.gguf")
    }

    func testHFGGUFComponentsRejectsOtherFormats() {
        XCTAssertNil(MLXAudioModelSpec.hfGGUFComponents(MLXAudioModelSpec.defaultId))
        XCTAssertNil(MLXAudioModelSpec.hfGGUFComponents("/Users/me/models/model.gguf"))
        XCTAssertNil(MLXAudioModelSpec.hfGGUFComponents("repo-only/model.gguf"))
    }

    func testFormatPredicates() {
        XCTAssertFalse(MLXAudioModelSpec.isGGUF(MLXAudioModelSpec.defaultId))
        XCTAssertTrue(MLXAudioModelSpec.isGGUF(MLXAudioModelSpec.funASRMLTNanoId))
        XCTAssertFalse(MLXAudioModelSpec.isLocalFile(MLXAudioModelSpec.funASRMLTNanoId))
        XCTAssertTrue(MLXAudioModelSpec.isLocalFile("/tmp/Fun-ASR.gguf"))
    }

    // MARK: - Display

    func testDisplayNameForRegistryAndLocalFile() {
        XCTAssertEqual(MLXAudioModelSpec.displayName(for: MLXAudioModelSpec.defaultId), "Qwen3-ASR-1.7B-8bit")
        XCTAssertEqual(
            MLXAudioModelSpec.displayName(for: "/x/y/Fun-ASR-MLT-Nano-2512-Q8_0.gguf"),
            "Fun-ASR-MLT-Nano-2512-Q8_0 (로컬)"
        )
    }

    func testRecordedIdHidesLocalPath() {
        XCTAssertEqual(MLXAudioModelSpec.recordedId(for: "/Users/me/models/Fun-ASR.gguf"), "Fun-ASR.gguf")
        XCTAssertEqual(MLXAudioModelSpec.recordedId(for: MLXAudioModelSpec.funASRMLTNanoId), MLXAudioModelSpec.funASRMLTNanoId)
    }

    // MARK: - Cache detection

    func testLocalGGUFCachedOnlyWhenFileExists() throws {
        let url = FileManager.default.temporaryDirectory
            .appendingPathComponent("whispree-test-\(UUID().uuidString).gguf")
        XCTAssertFalse(ModelManager.isModelCached(repoId: url.path))

        try Data([0]).write(to: url)
        defer { try? FileManager.default.removeItem(at: url) }
        XCTAssertTrue(ModelManager.isModelCached(repoId: url.path))
        XCTAssertEqual(MLXAudioModelSpec.sizeBytes(for: url.path), 1)
    }

    func testUnknownHFGGUFIsNotCached() {
        XCTAssertFalse(ModelManager.isModelCached(repoId: "whispree-test/does-not-exist/model.gguf"))
    }
}
