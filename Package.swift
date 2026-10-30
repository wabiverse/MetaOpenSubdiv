// swift-tools-version: 5.10
import PackageDescription

var osdExclude = [
  "osd/OpenCLD3D11VertexBuffer.cpp",
  "osd/OpenCLEvaluator.cpp",
  "osd/OpenCLPatchTable.cpp",
  "osd/OpenCLVertexBuffer.cpp",
  "osd/OpenCLGLVertexBuffer.cpp",
  "osd/D3D11ComputeEvaluator.cpp",
  "osd/D3D11LegacyGregoryPatchTable.cpp",
  "osd/D3D11PatchTable.cpp",
  "osd/D3D11VertexBuffer.cpp",
  "osd/CpuD3D11VertexBuffer.cpp",
  "osd/CudaD3D11VertexBuffer.cpp",
  "osd/CudaEvaluator.cpp",
  "osd/CudaGLVertexBuffer.cpp",
  "osd/CudaKernel.cu",
  "osd/CudaPatchTable.cpp",
  "osd/CudaVertexBuffer.cpp",
]
#if !os(macOS) && !os(visionOS) && !os(iOS) && !os(tvOS) && !os(watchOS)
  osdExclude += [
    "osd/MTLComputeEvaluator.mm",
    "osd/MTLLegacyGregoryPatchTable.mm",
    "osd/MTLMesh.mm",
    "osd/MTLPatchShaderSource.mm",
    "osd/MTLPatchTable.mm",
    "osd/MTLVertexBuffer.mm",
  ]
#endif

let package = Package(
  name: "MetaOpenSubdiv",
  platforms: [
    .macOS(.v14),
    .visionOS(.v1),
    .iOS(.v17),
    .tvOS(.v17),
    .watchOS(.v10),
  ],
  products: [
    .library(
      name: "OpenSubdiv",
      type: .dynamic,
      targets: ["OpenSubdiv"]
    ),
  ],
  dependencies: [
    .package(url: "https://github.com/wabiverse/MetaTBB.git", from: "1.0.0"),
    .package(url: "https://github.com/wabiverse/MetaOneTBB.git", from: "1.0.0"),
    .package(url: "https://github.com/wabiverse/MetaOpenMP.git", from: "1.0.0"),
  ],
  targets: [
    .target(
      name: "OpenSubdiv",
      dependencies: [
        .product(name: "MetaTBB", package: "MetaTBB"),
        .product(name: "OneTBB", package: "MetaOneTBB"),
        .product(name: "OpenMP", package: "MetaOpenMP"),
      ],
      exclude: osdExclude,
      publicHeadersPath: "include",
      cxxSettings: [
        .headerSearchPath("glLoader"),
        .define("_ALLOW_COMPILER_AND_STL_VERSION_MISMATCH", .when(platforms: [.windows])),
        .define("_ALLOW_KEYWORD_MACROS", to: "1", .when(platforms: [.windows])),
        .define("static_assert(_conditional, ...)", to: "", .when(platforms: [.windows])),
      ],
      linkerSettings: [
        .linkedFramework("Metal", .when(platforms: [.macOS, .iOS, .visionOS, .tvOS, .watchOS])),
        .linkedFramework("Foundation", .when(platforms: [.macOS, .iOS, .visionOS, .tvOS, .watchOS])),
      ]
    ),
  ],
  cLanguageStandard: .gnu17,
  cxxLanguageStandard: .cxx17
)
