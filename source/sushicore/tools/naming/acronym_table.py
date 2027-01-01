# acronym_table.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Lists every acronym a declared name is held to, in the one spelling it takes.

`K_ENFORCED` holds the spellings by field. `K_AMBIGUOUS` holds the ones left out on purpose, because
their capitalised form is also an ordinary word, so a finding could be wrong.
"""

from __future__ import annotations

K_ENFORCED: dict[str, str] = {
    "general": """
        ID UID GID UUID GUID OID PID TID IO UI UX GUI CLI TUI API ABI SDK IDE OS VM DB AI ML
        URL URI URN UTF UTF8 UTF16 UTF32 ASCII ANSI UTC ISO IEC IEEE POSIX WSL WMI COFF PDB
        DLL EXE MSVC GCC LLVM GDB LLDB CI CD CWD PATHEXT TTY PTY ANSI ASCII EOF EOL CRLF
        SHA SHA1 MD5 CRC HMAC AES RSA ECDSA GPG PGP SPDX CVE OEM FAQ RFC
    """,
    "data_and_files": """
        JSON JSONL YAML TOML XML HTML XHTML CSS SVG CSV TSV SQL NoSQL PDF PNG JPG JPEG GIF BMP
        TIFF EXR HDR KTX DDS FBX GLTF GLB USD MP3 MP4 AAC FLAC WAV MPEG AVI MIDI ZIP64
        CBOR BSON SGML RTF DTO ORM CRUD AST DOM JAXB JDBC ODBC MVCC ACL RBAC ABAC
    """,
    "network_and_web": """
        HTTP HTTPS TCP UDP IP TLS SSL DTLS SSH SFTP FTP SMTP IMAP POP3 DNS DHCP NTP ARP ICMP
        NAT VPN VLAN LAN WAN CDN CORS CSRF XSS XSRF SSRF JWT JWE JWS SAML LDAP SSO MFA OTP TOTP
        RPC gRPC RDP VNC MQTT AMQP QUIC CIDR FQDN MTU TTL QoS RTP RTSP RTMP WebRTC
        OAuth OIDC IPv4 IPv6 IPC DOH CQRS SLA SSR SEO PWA AJAX WASM XMPP VoIP IoT IIoT
        SaaS PaaS IaaS BaaS IaC DoS DDoS DMZ
    """,
    "hardware_and_compute": """
        CPU GPU NPU TPU APU DSP FPGA ASIC ALU FPU MMU DMA DRAM SRAM VRAM NVRAM ROM RAM SSD HDD
        NVMe PCI PCIe USB SATA SAS NUMA SMP SMT SIMD SIMT MIMD SPMD ISA RISC CISC AVX AVX2
        AVX512 SSE SSE2 CUDA ROCm SYCL USM SPIR SPIRV PTX LLC TLB MMIO IRQ ECC HPC
        BLAS LAPACK MKL MPI OpenMP OpenCL OpenACC DPCPP AOT JIT AoS SoA AoSoA FMA IEEE754
        FP16 FP32 FP64 BF16 INT8 NaN ULP HBM IOPS FLOPS MIPS
    """,
    "graphics": """
        RGB RGBA BGR BGRA SRGB HSV HSL YUV PBR BRDF BSDF BSSRDF BTDF GGX BVH TLAS BLAS
        AABB OBB SDF CSG NURBS UV UVW LOD HLOD HDR SDR LDR LUT AO SSAO HBAO GTAO RTAO SSR SSGI
        GI DDGI PCF PCSS CSM VSM TAA FXAA SMAA MSAA SSAA DLSS FSR TSR DOF DXT BC7 ASTC ETC2
        MRT RT RTX DXR PSO UBO SSBO VBO IBO FBO VAO MVP NDC FOV VFX GL HLSL GLSL MSL DXIL
        DXGI RHI WSI VR XR HMD DPI PPI FPS
    """,
    "simulation_and_engine": """
        ECS GJK EPA CCD TOI MTV PBD XPBD SPH FEM FVM FDM MPM PIC PGS TGS LCP MLCP CG PCG
        PDE RK4 IK FK DOF PID VRS SAH DBVT NPC FSM HFSM GOAP HUD GUI RPG FPS RTS MMO VFX SFX
        IMU INS GPS GNSS LiDAR RADAR EKF UKF SLAM ECEF ENU LLA RCS
    """,
    "machine_learning": """
        LLM NLP MLP CNN RNN LSTM GRU GAN VAE SGD Adam ReLU GeLU SiLU LoRA QLoRA MoE KV
        RLHF DPO PPO ONNX GGUF GGML BPE TTFT TPS VLM OCR ASR TTS KNN SVM PCA
    """,
    "languages_and_design": """
        SOLID RAII CRTP SFINAE ADL ODR RTTI STL PIMPL POJO MVC MVVM DI IoC TDD BDD FFI GC
        DSL IDL IR SSA DAG LR LL EBNF BNF LSP DAP REPL
    """,
}

#: Names that are no acronym but would read as one; each keeps the one spelling its owner gives it.
K_PROPER_NAMES: tuple[str, ...] = ("ImGui", "ImGuizmo", "IoU", "IoT")

K_AMBIGUOUS: str = """
    CFG    ACE ACID ACT ADD AGE ALE ANN ANT APT ARC ARM ART AS AT BAN BAR BASE BE BIND BLISS BOM CAB
    CAD CAM CAN CAP CAS CASE CAT CERT CHAP COM COOP COPE CS DAC DAL DAS DIN DIP ELF EPIC ETA
    FAST FIRST FLIP FS GEM GIMP GRASP GRUB HAL HAN HIP LAMP LEAP LED LIB LIFO MAC MAN MAP MIME
    MOM MOP MS NAP NED NEON NET NIC NOP OBJ ODE PAC PAN PAT PIN PING POD POP POST PS RAG RAT RAW
    REST RIP SAM SAT SEC SIM SIP SOAP SPA SUS TAP TEE THE TIP TS TUG VS WAVE WIDE ZIP
"""


def spellings(extra: tuple[str, ...] = ()) -> dict[str, str]:
    """Returns each enforced spelling under its lower case form; *extra* adds a repository's own."""
    words = [word for block in K_ENFORCED.values() for word in block.split()]
    return {word.lower(): word for word in (*words, *K_PROPER_NAMES, *extra) if word != "SOLID"}
