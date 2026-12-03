#!/usr/bin/env python3
# brings an upstream opensubdiv release into this package
#
#   Tools/update-opensubdiv.py <upstream opensubdiv checkout or archive>
#
# headers keep upstream's include paths (opensubdiv/far/topologyRefiner.h) so any code written
# against vanilla opensubdiv builds unchanged, the flat names the 1.x releases of this package used
# (OpenSubdiv/OSDAdaptiveTopologyRefiner.h) cannot stay beside them since a case insensitive disk
# sees OpenSubdiv and opensubdiv as one folder, Tools/flat-names.txt maps each old name to its new path

import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET = os.path.join(ROOT, "Sources", "OpenSubdiv")
INCLUDE = os.path.join(TARGET, "include")
VANILLA = os.path.join(INCLUDE, "opensubdiv")

LIBRARIES = ["far", "bfr", "hbr", "osd", "sdc", "vtr"]

# the word each library's flat header names start with
PREFIX = {"far": "Adaptive", "bfr": "Base", "hbr": "Bound", "osd": "Surface", "sdc": "Core", "vtr": "Vector"}

HEADER = (".h", ".hpp", ".inl")
SOURCE = (".cpp", ".mm")

# shader sources upstream turns into strings at build time, written here as .gen.h beside osd
KERNEL = (".glsl", ".metal", ".hlsl")

# upstream picks its metal paths with TARGET_OS_IOS || TARGET_OS_TV, which leaves visionOS out,
# and the cache mode it names there is the deprecated spelling, these make both cover every apple os
PATCHES = [
  ("TARGET_OS_IOS || TARGET_OS_TV", "TARGET_OS_IPHONE"),
  ("MTLResourceOptionCPUCacheModeDefault", "MTLResourceCPUCacheModeDefaultCache"),
  # where MetaOneTBB keeps its headers on every platform
  ("#include <tbb/", "#include <OneTBB/tbb/"),
]

# umbrella sections only some platforms can compile
GUARDS = [
  (r"^osd/(cl|opencl)", "WITH_OPENCL"),
  (r"^osd/cuda", "__CUDA__"),
  (r"^osd/(d3d11|cpuD3D11|cudaD3D11|clD3D11)", "WITH_DIRECTX"),
  (r"^osd/omp", "OPENSUBDIV_HAS_OPENMP"),
  (r"^osd/mtl", "defined(__APPLE__)"),
  (r"^osd/(gl(?!sl)|cpuGL|opengl)", "!defined(__APPLE__) && !defined(__ANDROID__)"),
]

# a mac also builds this package for android, so the manifest cannot exclude these and each guards itself
METAL = "// metal is only on apple platforms, a mac also builds this package for android\n#ifdef __APPLE__\n"
OPENGL = ("// desktop opengl only, apple platforms use metal and android has opengl es\n"
          "#if !defined(__APPLE__) && !defined(__ANDROID__)\n")


def guard(path, text):
  """compiles a whole source to nothing on platforms without its graphics api"""
  if re.match(r"osd/mtl.*\.mm$", path):
    opening = METAL
  elif re.match(r"(osd/(gl(?!sl)|cpuGL).*|glLoader/.*)\.cpp$", path):
    opening = OPENGL
  else:
    return text
  return opening + "\n" + text.rstrip("\n") + "\n\n#endif\n"


def stringify(line):
  """upstream's tools/stringify, one source line as a c string literal"""
  out, inconstant = [], False
  for i, c in enumerate(line):
    if c == '"':
      out.append("\\")
      inconstant = not inconstant
    if c == "\\" and i + 1 == len(line):
      out.append('"')
      return "".join(out)
    if inconstant and c == "\\":
      out.append("\\")
    out.append(c)
  out.append('\\n"')
  return "".join(out)


def stringified(path):
  with open(path, newline="") as f:
    text = f.read()
  # getline splits on newlines and still hands back the empty piece after the last one
  return "".join('"' + stringify(line) + "\n" for line in text.split("\n"))


def flat_name(path, existing):
  """far/topologyRefiner.h becomes OSDAdaptiveTopologyRefiner.h, keeping the case earlier releases used"""
  if path == "version.h":
    return "OSDVersion.h"
  library, base = path.split("/", 1)
  # opencl's files are cl*, the flat names spelled them out
  base = re.sub(r"^cl(?=[A-Z])", "OpenCL", base)
  name = "OSD" + PREFIX[library] + base[0].upper() + base[1:].replace("/", "")
  return existing.get(name.lower(), name)


def rewrite(text, here, headers):
  """spells relative includes with their full upstream path, headers no longer sit beside sources"""
  def replace(match):
    candidate = os.path.normpath(os.path.join(here, match.group(2)))
    if candidate in headers:
      return f"{match.group(1)}<opensubdiv/{candidate}>"
    return match.group(0)
  return re.sub(r'(#\s*(?:include|import)\s*)"([^"]+)"', replace, text)


def umbrella(headers):
  lines = ["#ifndef __OPENSUBDIV_H__", "#define __OPENSUBDIV_H__", ""]
  sections = {}
  for path in sorted(headers):
    # hbr is the legacy header only library, its headers only compile in one order so it stays out
    if path.endswith(".inl") or path.startswith("hbr/"):
      continue
    guard = next((g for pattern, g in GUARDS if re.match(pattern, path)), None)
    sections.setdefault(guard, []).append(path)
  for guard, paths in sorted(sections.items(), key=lambda item: item[0] or ""):
    if guard:
      lines.append(f"#if {guard}" if "defined" in guard else f"#ifdef {guard}")
    lines += [f"#include <opensubdiv/{path}>" for path in paths]
    if guard:
      lines.append("#endif")
  lines += ["", "#endif  // __OPENSUBDIV_H__", ""]
  return "\n".join(lines)


def main():
  upstream = os.path.abspath(sys.argv[1])
  source = os.path.join(upstream, "opensubdiv")

  # the flat names the 1.x releases used, kept as a table for code moving to the vanilla paths
  table = os.path.join(ROOT, "Tools", "flat-names.txt")
  existing = {}
  if os.path.isfile(table):
    existing = {line.split()[0].lower(): line.split()[0] for line in open(table) if line.strip()}

  headers, sources, kernels = ["version.h"], ["version.cpp"], []
  for library in LIBRARIES:
    for name in sorted(os.listdir(os.path.join(source, library))):
      path = f"{library}/{name}"
      if name.endswith(HEADER):
        headers.append(path)
      elif name.endswith(SOURCE):
        sources.append(path)
      elif name.endswith(KERNEL):
        kernels.append(path)
  kernels += ["osd/patchBasisTypes.h", "osd/patchBasis.h"]

  shutil.rmtree(INCLUDE, ignore_errors=True)
  os.makedirs(VANILLA)
  for library in LIBRARIES + ["glLoader"]:
    shutil.rmtree(os.path.join(TARGET, library), ignore_errors=True)
  if os.path.exists(os.path.join(TARGET, "version.cpp")):
    os.remove(os.path.join(TARGET, "version.cpp"))

  for path in headers:
    destination = os.path.join(INCLUDE, "opensubdiv", path)
    os.makedirs(os.path.dirname(destination), exist_ok=True)
    shutil.copy2(os.path.join(source, path), destination)
  # cmake defines ANDROID, compilers define __ANDROID__
  opengl = os.path.join(INCLUDE, "opensubdiv", "osd", "opengl.h")
  with open(opengl) as f:
    text = f.read()
  with open(opengl, "w") as f:
    f.write(text.replace("#elif defined(ANDROID)\n", "#elif defined(ANDROID) || defined(__ANDROID__)\n"))
  with open(table, "w") as f:
    f.writelines(f"{flat_name(path, existing)} opensubdiv/{path}\n" for path in headers)

  for path in sources:
    with open(os.path.join(source, path)) as f:
      text = rewrite(f.read(), os.path.dirname(path), headers)
    for old, new in PATCHES:
      text = text.replace(old, new)
    destination = os.path.join(TARGET, path)
    os.makedirs(os.path.dirname(destination), exist_ok=True)
    with open(destination, "w") as f:
      f.write(guard(path, text))

  for path in kernels:
    generated = re.sub(r"\.[^.]+$", ".gen.h", path)
    with open(os.path.join(TARGET, generated), "w") as f:
      f.write(stringified(os.path.join(source, path)))

  # the opengl loader opensubdiv carries for itself, found through a header search path
  shutil.copytree(os.path.join(upstream, "glLoader"), os.path.join(TARGET, "glLoader"),
                  ignore=shutil.ignore_patterns("CMakeLists.txt"))
  for name in ("glApi.cpp", "glLoader.cpp"):
    path = os.path.join(TARGET, "glLoader", name)
    with open(path) as f:
      text = f.read()
    with open(path, "w") as f:
      f.write(guard(f"glLoader/{name}", text))

  with open(os.path.join(INCLUDE, "OpenSubdiv.h"), "w") as f:
    f.write(umbrella(headers))
  # the module keeps its name, swiftpm would otherwise want an umbrella header inside a folder of that name
  with open(os.path.join(INCLUDE, "module.modulemap"), "w") as f:
    f.write('module OpenSubdiv {\n  umbrella header "OpenSubdiv.h"\n  export *\n}\n')

  for name in ("LICENSE.txt", "NOTICE.txt", "README.md"):
    if os.path.exists(os.path.join(upstream, name)):
      shutil.copy2(os.path.join(upstream, name), os.path.join(TARGET, name))

  version = re.search(r"#define OPENSUBDIV_VERSION v(\w+)", open(os.path.join(source, "version.h")).read()).group(1)
  print(f"opensubdiv {version.replace('_', '.')}: {len(headers)} headers, {len(sources)} sources, {len(kernels)} kernels")


if __name__ == "__main__":
  main()
