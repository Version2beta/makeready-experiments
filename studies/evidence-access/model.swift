import Foundation
import FoundationModels

// One fresh local session per turn; never fall back to a hosted service.
@main struct LocalModel {
    static func main() async throws {
        guard SystemLanguageModel.default.availability == .available else {
            FileHandle.standardError.write(Data("Local model unavailable\n".utf8))
            Foundation.exit(2)
        }
        let data = FileHandle.standardInput.readDataToEndOfFile()
        guard data.count <= 8192, let prompt = String(data: data, encoding: .utf8) else {
            Foundation.exit(2)
        }
        let session = LanguageModelSession()
        let response = try await session.respond(to: prompt, options: GenerationOptions(sampling: .greedy, maximumResponseTokens: 220))
        print(response.content)
    }
}
