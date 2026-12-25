<!-- Parent: ../AGENTS.md -->
<!-- Generated: 2026-03-23 -->

# STT

## Purpose
Speech-to-Text 프로바이더. 프로토콜 추상화로 WhisperKit / Groq Cloud / MLX Audio 간 런타임 전환.

> **Note**: 이전 문서에서 "Lightning"으로 표기된 프로바이더는 `MLXAudioProvider`의 구 명칭.

## Key Files

| File | Description |
|------|-------------|
| `STTProvider.swift` | `protocol STTProvider: AnyObject, Sendable` — **NOT @MainActor**, `transcribe()` + `transcribeStream()` |
| `STTService.swift` | STT 오케스트레이션, 프로바이더 호출 래핑 |
| `WhisperKitProvider.swift` | 로컬 CoreML+ANE, `whisper-large-v3-turbo`. 도메인 단어 → promptTokens 주입 지원. `@unchecked Sendable` |
| `GroqSTTProvider.swift` | Groq Cloud API — `[Float]` → WAV 변환 → multipart 업로드. `@unchecked Sendable` |
| `MLXAudioProvider.swift` | mlx-audio Python worker와 stdin/stdout 파이프 통신. 모델 ID만 바꾸면 다양한 STT 모델 지원 (`.gguf` id는 worker가 transcribe.cpp로 실행). `@unchecked Sendable` |

## For AI Agents

### Working In This Directory
- **STTProvider는 NOT @MainActor** — ML 추론은 반드시 백그라운드 실행 (MainActor deadlock 방지)
- 모든 프로바이더는 `@unchecked Sendable` — concurrent 접근 안전성은 내부적으로 보장
- `WhisperKitProvider`에 `promptTokens` 주입하면 도메인 특화 단어 인식률 향상
- `GroqSTTProvider`는 `[Float]` → WAV 바이너리 변환이 핵심 — 헤더 포맷 주의
- `MLXAudioProvider`는 `mlx-worker/` Python 프로세스와 stdin/stdout JSON 파이프로 통신. mlx-audio 지원 모델 전부 사용 가능
- 모델 ID 형식은 `MLXAudioModelSpec` 참고: `org/repo`(mlx-audio) / `org/repo/file.gguf`(HF GGUF) / `/abs/path.gguf`(로컬 GGUF). GGUF는 worker가 `transcribe-cpp`로 실행하고 Silero VAD로 쉼 단위 분할 후 구간별 전사 (Fun-ASR가 첫 쉼 뒤를 버리는 문제 대응). 한국어는 hotword("한국어")를 함께 넘긴다 — 짧은 구간이 중국어·일본어로 나오는 문제 대응
- 번들의 `mlx_worker.py`/`pyproject.toml`은 내용이 다를 때마다 Application Support로 다시 복사된다. setup은 매번 `uv sync`를 먼저 실행한다(변경 없으면 거의 즉시) — `uv run`의 암묵적 sync에 맡기면 ready 타임아웃(10초)에 걸릴 수 있음
- worker stdout은 JSON 응답 전용. transcribe.cpp/ggml 로그는 stderr로 나가며 provider가 `/dev/null`로 버린다

### Testing
- `WhispreeTests/Services/AudioServiceTests.swift` (오디오 관련)
- `WhispreeTests/E2E/PipelineE2ETests.swift` (WhisperKit 실제 모델 로딩 포함, 첫 실행 ~24초)

<!-- MANUAL: -->
