// swift-tools-version: 5.10
import PackageDescription

// a library that exports nothing can not be a dll, so windows links it into whatever uses it
#if os(Windows)
  let libraryType: Product.Library.LibraryType? = nil
#else
  let libraryType: Product.Library.LibraryType? = .dynamic
#endif

// onetbb's library name, libtbb.12.dylib on apple platforms, tbb12.dll on windows, libtbb.so elsewhere
#if os(Windows)
  let tbbLibrary = "tbb12"
#elseif os(Linux) || os(Android) || os(OpenBSD)
  let tbbLibrary = "tbb"
#else
  let tbbLibrary = "tbb.12"
#endif

// opensubdiv's cuda, opencl and directx backends need sdks this package does not ship
// vanilla usd builds it without openmp too, tbb does that work
var osdExclude = [
  "osd/clD3D11VertexBuffer.cpp",
  "osd/clEvaluator.cpp",
  "osd/clGLVertexBuffer.cpp",
  "osd/clPatchTable.cpp",
  "osd/clVertexBuffer.cpp",
  "osd/cpuD3D11VertexBuffer.cpp",
  "osd/cudaD3D11VertexBuffer.cpp",
  "osd/cudaEvaluator.cpp",
  "osd/cudaGLVertexBuffer.cpp",
  "osd/cudaPatchTable.cpp",
  "osd/cudaVertexBuffer.cpp",
  "osd/d3d11ComputeEvaluator.cpp",
  "osd/d3d11LegacyGregoryPatchTable.cpp",
  "osd/d3d11PatchTable.cpp",
  "osd/d3d11VertexBuffer.cpp",
  "osd/ompEvaluator.cpp",
  "osd/ompKernel.cpp",
  "LICENSE.txt",
  "NOTICE.txt",
  "README.md",
]
// vanilla builds opensubdiv without opengl on every apple platform, metal does that work there
// those sources are guarded instead of excluded, this manifest only knows the machine building it
#if !os(macOS)
  osdExclude += [
    "osd/mtlComputeEvaluator.mm",
    "osd/mtlLegacyGregoryPatchTable.mm",
    "osd/mtlMesh.mm",
    "osd/mtlPatchShaderSource.mm",
    "osd/mtlPatchTable.mm",
    "osd/mtlVertexBuffer.mm",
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
      type: libraryType,
      targets: ["OpenSubdiv"]
    ),
  ],
  dependencies: [
    .package(url: "https://github.com/wabiverse/MetaOneTBB.git", from: "2.0.3"),
  ],
  targets: [
    .target(
      name: "OpenSubdiv",
      dependencies: [
        .product(name: tbbLibrary, package: "MetaOneTBB"),
      ],
      exclude: osdExclude,
      publicHeadersPath: "include",
      cxxSettings: [
        .headerSearchPath("glLoader"),
        // what upstream's cmake defines for the backends this package builds
        .define("OSD_USES_INTERNAL_GLAPILOADER", .when(platforms: [.linux, .windows])),
        .define("OPENSUBDIV_HAS_OPENGL", .when(platforms: [.linux, .windows])),
        .define("OPENSUBDIV_HAS_TBB"),
        .define("OPENSUBDIV_HAS_METAL", .when(platforms: [.macOS, .iOS, .visionOS, .tvOS, .watchOS])),
        .define("_USE_MATH_DEFINES", .when(platforms: [.windows])),
        .define("NOMINMAX", .when(platforms: [.windows])),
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
