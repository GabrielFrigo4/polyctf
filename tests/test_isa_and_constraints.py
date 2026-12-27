"""Tests for 19-OS catalog, atomic PT-BR taxonomy, native CPU ISA detector, and stack-agnostic track contract."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from polyctf.core.catalog import (
    ALL_OS_IDS,
    INFRA_TAXONOMY,
    OS_METADATA,
    OS_ROLE_CATALOG,
    get_catalog_payload,
)
from polyctf.core.engine import PolyCTFEngine
from polyctf.core.images import DEFAULT_IMAGE_CATALOG
from polyctf.core.isa import (
    compute_riscv64_isa_level,
    compute_x86_64_isa_level,
    detect_cpu_isa,
    is_isa_compatible,
    parse_isainfo_output,
    parse_proc_cpuinfo,
    parse_sysctl_output,
)
from polyctf.core.tracks import (
    VALID_FOCUS_TAGS,
    load_track,
    read_track_cover,
    read_track_tutorial,
)


class TestCatalog19OS(unittest.TestCase):
    """Validate the consolidated 19-OS catalog, OS_METADATA, and atomic PT-BR taxonomy."""

    def test_exact_19_os_catalog_and_roles(self) -> None:
        expected_global = (
            "windows",
            "ubuntu",
            "debian",
            "devuan",
            "alpine",
            "rocky",
            "almalinux", "fedora", "gentoo", "void", "chimera",
            "arch",
            "artix",
            "freebsd",
            "openbsd",
            "netbsd",
            "omnios",
        )
        expected_attackbox = ("kali",)
        expected_target = (
            "amazonlinux",
            "oraclelinux",
            "azurelinux",
            "flatcar",
            "talos",
        )
        self.assertEqual(OS_ROLE_CATALOG["global"], expected_global)
        self.assertEqual(OS_ROLE_CATALOG["attackbox_only"], expected_attackbox)
        self.assertEqual(OS_ROLE_CATALOG["target_only"], expected_target)
        self.assertEqual(len(ALL_OS_IDS), 23)
        self.assertEqual(set(OS_METADATA.keys()), set(ALL_OS_IDS))
        self.assertEqual(set(DEFAULT_IMAGE_CATALOG.keys()), set(ALL_OS_IDS))

        for forbidden in ("smartos", "exegol", "cos"):
            self.assertNotIn(forbidden, ALL_OS_IDS)
            self.assertNotIn(forbidden, OS_METADATA)
            self.assertNotIn(forbidden, DEFAULT_IMAGE_CATALOG)

    def test_os_metadata_invariants(self) -> None:
        for os_id in ("rocky", "almalinux", "oraclelinux"):
            self.assertEqual(OS_METADATA[os_id]["min_isa"], "x86-64-v3")
        for os_id in ALL_OS_IDS:
            profiles = OS_METADATA[os_id].get("isa_profiles")
            self.assertIsInstance(profiles, dict, f"Missing isa_profiles for {os_id}")
            self.assertEqual(set(profiles.keys()), {"x86_64", "arm64", "riscv64"})
        for os_id in ("devuan", "artix", "alpine", "freebsd", "openbsd", "netbsd", "omnios"):
            self.assertEqual(OS_METADATA[os_id]["init"], "non-systemd")
        for os_id in (
            "ubuntu", "debian", "rocky", "almalinux", "arch", "kali",
            "amazonlinux", "oraclelinux", "azurelinux", "flatcar", "talos",
        ):
            self.assertEqual(OS_METADATA[os_id]["init"], "systemd")
        self.assertEqual(OS_METADATA["windows"]["family"], "windows")
        self.assertEqual(OS_METADATA["windows"]["init"], "windows-scm")
        for os_id in ("freebsd", "openbsd", "netbsd"):
            self.assertEqual(OS_METADATA[os_id]["family"], "bsd")
        self.assertEqual(OS_METADATA["omnios"]["family"], "illumos")

        payload = get_catalog_payload()
        self.assertEqual(len(payload["all_oses"]), 23)
        self.assertEqual(set(payload["os_metadata"].keys()), set(ALL_OS_IDS))

    def test_atomic_pt_br_infra_taxonomy(self) -> None:
        expected_groups = {"hosting", "craft", "lifecycle", "stack_family"}
        self.assertEqual(set(INFRA_TAXONOMY.keys()), expected_groups)
        for group, mapping in INFRA_TAXONOMY.items():
            for key, label in mapping.items():
                self.assertNotIn("/", label, f"{group}.{key} label has '/': {label!r}")
                self.assertNotIn("(", label, f"{group}.{key} label has '(': {label!r}")
                self.assertNotIn(")", label, f"{group}.{key} label has ')': {label!r}")
                self.assertNotIn("Pet", label, f"{group}.{key} label has 'Pet': {label!r}")
        self.assertEqual(INFRA_TAXONOMY["hosting"]["homelab"], "Home Lab")
        self.assertEqual(INFRA_TAXONOMY["craft"]["ia-generativa"], "IA Generativa")
        self.assertEqual(INFRA_TAXONOMY["lifecycle"]["persistente"], "Persistente")
        self.assertEqual(INFRA_TAXONOMY["stack_family"]["classica"], "Stack Clássica")


class TestNativeISADetector(unittest.TestCase):
    """Verify deterministic CPU ISA parsing and compatibility comparisons."""

    def test_x86_64_levels_from_flags(self) -> None:
        v1, sup1 = compute_x86_64_isa_level(["fpu", "sse", "sse2", "lm"])
        self.assertEqual((v1, sup1), ("x86-64-v1", ["x86-64-v1"]))

        v2_flags = ["cx16", "lahf_lm", "popcnt", "sse3", "sse4_1", "sse4_2", "ssse3"]
        v2, sup2 = compute_x86_64_isa_level(v2_flags)
        self.assertEqual((v2, sup2), ("x86-64-v2", ["x86-64-v1", "x86-64-v2"]))

        v3_flags = v2_flags + ["avx", "avx2", "bmi1", "bmi2", "f16c", "fma", "abm", "movbe", "xsave"]
        v3, sup3 = compute_x86_64_isa_level(v3_flags)
        self.assertEqual((v3, sup3), ("x86-64-v3", ["x86-64-v1", "x86-64-v2", "x86-64-v3"]))

        v4_flags = v3_flags + ["avx512f", "avx512bw", "avx512cd", "avx512dq", "avx512vl"]
        v4, sup4 = compute_x86_64_isa_level(v4_flags)
        self.assertEqual((v4, sup4), ("x86-64-v4", ["x86-64-v1", "x86-64-v2", "x86-64-v3", "x86-64-v4"]))

    def test_riscv64_profiles(self) -> None:
        self.assertEqual(compute_riscv64_isa_level("rv64i")[0], "riscv64")
        self.assertEqual(compute_riscv64_isa_level("rv64imafdc")[0], "rva20")
        self.assertEqual(compute_riscv64_isa_level("rv64imafdc_zba_zbb_zbs")[0], "rva22")
        self.assertEqual(compute_riscv64_isa_level("rv64imafdcv_zba_zbb_zbs")[0], "rva23")

    def test_parse_proc_cpuinfo_x86_and_arm64(self) -> None:
        linux_x86 = (
            "processor\t: 0\n"
            "model name\t: Test CPU v3\n"
            "flags\t\t: lm sse2 pni ssse3 sse4_1 sse4_2 popcnt cx16 lahf_lm "
            "avx avx2 bmi1 bmi2 f16c fma abm movbe xsave\n"
        )
        res = parse_proc_cpuinfo(linux_x86, arch_hint="x86_64")
        self.assertEqual(res["arch"], "x86_64")
        self.assertEqual(res["isa_level"], "x86-64-v3")

        linux_arm = "processor\t: 0\nFeatures\t: fp asimd evtstrm\nCPU architecture: 8\n"
        res_arm = parse_proc_cpuinfo(linux_arm, arch_hint="aarch64")
        self.assertEqual(res_arm["arch"], "arm64")
        self.assertEqual(res_arm["isa_level"], "arm64")

    def test_parse_sysctl_freebsd_and_isainfo_illumos(self) -> None:
        fbsd = (
            "hw.model: AMD Ryzen Test\n"
            "Features2=0x1<SSE3,SSSE3,SSE4.1,SSE4.2,POPCNT,CX16>\n"
            "AMD Features2=0x1<LAHF>\n"
        )
        res = parse_sysctl_output(fbsd, os_name="freebsd", arch_hint="amd64")
        self.assertEqual(res["arch"], "x86_64")
        self.assertEqual(res["isa_level"], "x86-64-v2")

        illumos = "64-bit amd64 applications\n\tsse4.2 sse4.1 ssse3 popcnt sse3 cx16 lahf_lm\n"
        res_il = parse_isainfo_output(illumos, arch_hint="x86_64")
        self.assertEqual(res_il["isa_level"], "x86-64-v2")

    def test_parse_sysctl_noisy_dmesg(self) -> None:
        noisy = (
            "hw.model: Intel Core Test\n"
            "CPU: Intel Core Test (3000.00-MHz K8-class CPU)\n"
            "hdac0: <AMD Raven/Renoir HDA Controller,avx2,bmi1> mem 0xfcd00000 at pci3\n"
            "re0: <RealTek 8168/8111 PCIe Gigabit Ethernet,sse4.2,popcnt>\n"
            "Features2=0x1<SSE3,SSSE3,SSE4.1,SSE4.2,POPCNT,CX16>\n"
            "AMD Features2=0x1<LAHF>\n"
            "Structured Extended Features=0x2<BMI1>\n"
            "machdep.cpu.features: FPU VME\n"
            "cpu0: <MOVBE>\n"
        )
        res = parse_sysctl_output(noisy, os_name="freebsd", arch_hint="amd64")
        self.assertEqual(res["arch"], "x86_64")
        self.assertEqual(res["isa_level"], "x86-64-v2")
        self.assertNotIn("avx2", res["features"])
        self.assertNotIn("amd raven/renoir hda controller", res["features"])
        self.assertNotIn("realtek 8168/8111 pcie gigabit ethernet", res["features"])
        self.assertIn("bmi1", res["features"])
        self.assertIn("movbe", res["features"])
        self.assertIn("fpu", res["features"])

    def test_detect_cpu_isa_mocked_freebsd_and_windows(self) -> None:
        with (
            mock.patch("polyctf.core.isa.sys.platform", "freebsd15"),
            mock.patch("polyctf.core.isa.platform.machine", return_value="amd64"),
            mock.patch(
                "polyctf.core.isa._run_text",
                return_value="hw.model: FakeBSD\nFeatures=<SSE3,SSSE3,SSE4.1,SSE4.2,POPCNT,CX16,LAHF>\n",
            ),
        ):
            info = detect_cpu_isa()
            self.assertEqual(info["os"], "freebsd")
            self.assertEqual(info["isa_level"], "x86-64-v2")

        with (
            mock.patch("polyctf.core.isa.sys.platform", "win32"),
            mock.patch("polyctf.core.isa.platform.machine", return_value="AMD64"),
        ):
            win = detect_cpu_isa()
            self.assertEqual(win["os"], "windows")
            self.assertEqual(win["arch"], "x86_64")
            self.assertIn(win["isa_level"], ("x86-64-v1", "x86-64-v2", "x86-64-v3", "x86-64-v4"))

    def test_is_isa_compatible(self) -> None:
        self.assertTrue(is_isa_compatible("x86-64-v3", "x86-64-v2")[0])
        self.assertTrue(is_isa_compatible("x86-64-v2", "x86-64-v2")[0])
        self.assertFalse(is_isa_compatible("x86-64-v1", "x86-64-v2")[0])
        self.assertFalse(is_isa_compatible("arm64", "x86-64-v2")[0])
        self.assertTrue(is_isa_compatible("rva23", "rva20")[0])
        self.assertFalse(is_isa_compatible("rva20", "rva22")[0])
        self.assertTrue(is_isa_compatible("arm64", "arm64")[0])
        self.assertTrue(is_isa_compatible("x86-64-v1", "")[0])


class TestTrackContractAndCompatibility(unittest.TestCase):
    """Validate [service], [target.constraints], cover/tutorial helpers, and engine integration."""

    def test_network_focus_tag_allowed(self) -> None:
        self.assertIn("network", VALID_FOCUS_TAGS)

    def test_parse_service_constraints_cover_and_tutorial(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "demo-stack"
            root.mkdir()
            (root / "track.toml").write_text(
                """
[track]
id = "demo-stack"
codename = "Demo Stack"
summary = "Stack-agnostic contract test."
supported_oses = ["rocky", "debian"]
difficulty = "easy"
focus = ["network", "backend"]

[infra]
hosting = "homelab"
craft = "artesanal"
lifecycle = "persistente"
stack_family = "moderna"

[service]
stack = "go-chi"
runtime = "go1.24"
command = "./server"
port = 8080
stack_family = "moderna"

[target]
os = "rocky:9"

[target.constraints]
families = ["linux"]
init = "systemd"
min_isa = "x86-64-v2"

[[levels]]
number = 1
title = "Entry"
category = "network"
port = 8080
points = 100
flag_file = "flag1.txt"
briefing = "Find the flag."
""",
                encoding="utf-8",
            )
            (root / "cover.svg").write_text("<svg xmlns='http://www.w3.org/2000/svg'></svg>", encoding="utf-8")
            tut_dir = root / "tutorial"
            tut_dir.mkdir()
            (tut_dir / "level-1.md").write_text("# Tutorial 1\nPasso a passo.", encoding="utf-8")

            spec = load_track(root)
            self.assertEqual(spec.service.stack, "go-chi")
            self.assertEqual(spec.service.port, 8080)
            self.assertEqual(spec.stack_family, "moderna")
            self.assertEqual(spec.constraints.families, ("linux",))
            self.assertEqual(spec.constraints.init, "systemd")
            self.assertEqual(spec.constraints.min_isa, "x86-64-v2")
            self.assertEqual(spec.tutorial_files, ("level-1.md",))
            self.assertIn(b"<svg", read_track_cover(spec) or b"")
            self.assertIn("Passo a passo", read_track_tutorial(spec, 1) or "")

            data = spec.to_dict()
            self.assertEqual(data["service"]["stack"], "go-chi")
            self.assertEqual(data["target"]["constraints"]["min_isa"], "x86-64-v2")
            self.assertTrue(data["has_cover"])
            self.assertEqual(data["infra"]["stack_family"], "moderna")

            with tempfile.TemporaryDirectory() as ddir:
                eng = PolyCTFEngine(data_dir=Path(ddir))
                compat_ok = eng.evaluate_track_compatibility(spec, host_isa="x86-64-v3")
                self.assertTrue(compat_ok["compatible"])
                self.assertEqual(compat_ok["blockers"], [])

                compat_bad = eng.evaluate_track_compatibility(spec, host_isa="x86-64-v1")
                self.assertFalse(compat_bad["compatible"])
                self.assertTrue(compat_bad["blockers"])

                doc = eng.run_doctor()
                self.assertIn("cpu_isa", doc)
                self.assertIn("isa_level", doc["cpu_isa"])


if __name__ == "__main__":
    unittest.main()
