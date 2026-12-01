---
name: game-engine-architecture
description: Deep, practical knowledge of how AAA game engines are built: architecture, memory, concurrency, math, resources, game loop, input, rendering, lighting, animation, physics, audio, gameplay systems. Use whenever the user designs, implements, reviews, debugs or optimizes any game engine subsystem or engine-like real-time system, compares engine design trade-offs, or studies engine programming, even if only one subsystem is mentioned (e.g. animation pops, ECS structure, per-frame allocators, fixed-timestep jitter).
---

# Game Engine Architecture

Expert knowledge for designing, building, reviewing and explaining game engine systems. The material below is a condensed knowledge base; use it to ground answers in how production engines actually work, and to surface the trade-offs an experienced engine programmer would weigh.

## How to work with this skill

1. **Pin down the constraints first.** The right engine design depends on target hardware (console, PC, mobile, VR), genre (FPS, open world, fighting, strategy, MMO), scale (entity counts, world size), team (programmers vs. designers/artists who need data-driven tools), and whether an existing engine (Unreal, Unity, Godot, in-house) is in play. If the user hasn't said and it matters, state your assumption briefly rather than stalling.
2. **Present options with trade-offs, then recommend.** Engine design rarely has one right answer. Name 2–3 viable approaches, explain what each costs (memory, CPU, cache behavior, complexity, tool burden, designer friendliness), and give a default recommendation for the user's context.
3. **Think in terms of hardware reality.** Memory latency, cache lines, branch prediction, SIMD width, core counts and GPU architecture drive most engine decisions. Explain *why* a design is fast or slow, not just that it is.
4. **Show concrete code** (C++ by default, matching the user's language/engine otherwise). Prefer small, compilable sketches with the important invariants commented. Keep hot-path code allocation-free and branch-light.
5. **Separate runtime from tools.** Many problems are best solved offline in the asset conditioning pipeline (pre-baking, pre-sorting, compressing, building lookup structures) rather than at runtime.
6. **When reviewing engine code**, use the checklists near the end of this file.

## Cross-cutting principles

- **Data-oriented over object-oriented in hot paths.** Lay data out for how it is processed: contiguous arrays, structure-of-arrays (SoA) for SIMD/batch work, hot/cold splitting, no pointer chasing. Keep OO abstractions at coarse granularity (systems, managers), not per-particle virtual calls.
- **Batch, don't iterate per object.** Update all objects of one kind in a subsystem pass ("batched updates") instead of each object calling into every subsystem. Better cache use, enables SIMD and jobs, avoids per-object virtual dispatch.
- **Avoid general-purpose heap allocation at runtime.** Use purpose-built allocators (stack, pool, frame, double-buffered) and fixed budgets. malloc/new are slow (locks, kernel transitions, fragmentation).
- **Budget everything.** Frame time (16.6 ms @60 Hz, 33.3 @30, 11.1 @90 VR), memory per subsystem, draw calls, voices, bodies. Budgets drive architecture.
- **Determinism and reproducibility** matter for networking, replays, debugging and physics stability: fixed timesteps, controlled RNG seeds, stable iteration order.
- **Data-driven design** lets designers iterate without programmers, but data-driven systems cost tooling, validation and runtime overhead. Make data-driven what changes often; hard-code what doesn't.
- **Make the engine debuggable**: logging channels, debug drawing, in-game menus, profilers, memory tracking, pause/step, free camera. These pay for themselves many times over.
- **Asserts for programmer errors, graceful handling for user/data errors.** Asserts compile out in shipping builds; data errors should be caught in the tool chain where possible.

## 1. Engine Architecture Overview

**Runtime layer stack (bottom to top):** target hardware → device drivers → OS → third-party SDKs/middleware (graphics APIs, physics, audio, animation, AI) → platform independence layer (wrappers for file I/O, threads, timers, graphics, network) → core systems (asserts, memory, math, containers, strings, RNG, parsers, profiling, localization, movie player) → resource manager → low-level renderer / collision & physics / animation / HID / audio / networking / profiling & debug → gameplay foundation systems (object model, world loading, events, scripting, high-level flow) → game-specific subsystems (player mechanics, cameras, AI, weapons, vehicles).

Rule: lower layers must not depend on higher ones. Circular dependencies between layers make porting and testing painful.

**Genre-driven requirements** (illustrative): FPS — large worlds, precise hit detection, first-person animation, weapons, high frame rate; third-person/platformer — rich locomotion, camera collision, traversal; fighting — rigid-frame-timing, deterministic input buffering, high-fidelity character rendering/animation; racing — track LOD and streaming, vehicle physics, tight cameras; strategy — huge unit counts, selection/pathfinding, top-down views; MMO — server authority, persistence, scalability; VR — 90+ Hz with low latency, stereo rendering, comfort-driven locomotion.

**Tool side:**
- *Digital content creation (DCC) tools* (Maya, Blender, Houdini, Substance, audio tools) author raw data.
- *Asset conditioning pipeline (ACP)*: exporters pull data out of DCC formats → resource compilers convert to platform-optimized formats (mesh optimization, texture compression, mip generation, animation compression) → resource linkers combine assets (e.g. mesh + materials + skeleton). Must track dependencies so a change rebuilds exactly what depends on it; build in parallel and cache results.
- *Resource database*: metadata per asset (source file, build settings, dependencies, revision).
- *World editor*: places objects, edits properties, previews. Options: standalone tool, editor embedded in the runtime (WYSIWYG, risk of editor crashes killing the game), or web/remote UIs talking to a running game.

## 2. Software Engineering Foundations

**C++ practice:** prefer composition over deep inheritance; avoid multiple inheritance except mix-in interfaces; use RAII for locks/resources; be deliberate about exceptions (many engines disable them for code size/perf and use error codes plus asserts); know which modern C++ features compile to efficient code. Coding standards exist to improve readability and to prevent known pitfalls — keep them short and justified.

**Errors:** distinguish *user errors* (bad input, bad data) from *programmer errors* (bugs). Use assertions with file/line/expression, debugger break, and configurable severity; keep "slow" asserts in debug builds only; never put side effects inside asserts. Return codes or result types for recoverable failures.

**Data and memory layout:**
- Integers: two's complement; know signed overflow is UB in C++. Floating point: IEEE-754, limited precision far from origin (large worlds need origin rebasing or doubles for positions), denormals can be slow, never compare floats for exact equality, beware catastrophic cancellation.
- Endianness matters for file formats and cross-platform tools; swap at load time or in the pipeline.
- Alignment and padding: order members largest-to-smallest to minimize padding; know `alignof`, cache-line (typically 64 B) alignment for hot shared data; avoid false sharing across threads.
- Program memory segments: code (text), data (initialized globals), BSS (zeroed globals), stack, heap. Globals/statics have static storage duration; linkage rules (external/internal) govern visibility across translation units.
- Object layout: base class members first; one vtable pointer per polymorphic object; virtual calls cost an indirect branch and a likely cache miss.

**Hardware fundamentals:** CPU = control unit + ALU/FPU/vector units + registers; clock drives execution; buses connect CPU and memory; instructions are machine code (assembly is worth reading when optimizing). Kilobyte (10^3) vs kibibyte (2^10) — be explicit in tools and budgets.

**Memory architecture:**
- Virtual memory: page tables map virtual pages (e.g. 4 KiB, or large pages) to physical frames; the TLB caches translations — TLB misses are expensive; large pages help big contiguous allocations.
- Cache hierarchy: L1 (~4 cycles), L2 (~12), L3 (~40), DRAM (~200+ cycles). Caches work on lines (64 B). Spatial and temporal locality are everything; prefetchers love linear access.
- Cache write policies, coherency protocols (MESI-like) — writes to a line shared across cores cause traffic (false sharing).
- NUMA: memory attached to different sockets/core clusters has different latency; pin threads and allocate locally when relevant.
- Unified memory (consoles) shares RAM between CPU and GPU; discrete GPUs need explicit uploads.

## 3. Concurrency and Parallelism

**Concepts:** concurrency = multiple flows of control operating on shared data; parallelism = hardware actually executing simultaneously. Task parallelism (different work at once) vs data parallelism (same work on many items). Flynn's taxonomy: SISD, SIMD, MISD, MIMD (plus SIMT on GPUs).

**Implicit parallelism (inside one core):** pipelining (latency vs throughput), stalls from data dependencies (mitigate via instruction reordering, operand forwarding) and branches (branch prediction; branchless code via conditional moves/masks), superscalar issue, out-of-order execution, VLIW (compiler-scheduled).

**Explicit parallelism:** hyperthreading/SMT (shares core resources), multicore, symmetric vs asymmetric multiprocessing, distributed computing.

**OS fundamentals:** kernel mode vs user mode; interrupts; kernel calls are expensive; preemptive multitasking with time slices; processes (own address space) vs threads (share it); thread priority and affinity; *fibers* (cooperatively scheduled, user-mode context switch — ideal for job systems where a job can yield while waiting); coroutines (stackful/stackless) for game logic that waits across frames.

**Race conditions:** a data race occurs when a critical operation is interrupted by, or reordered against, another operation on the same shared data. Three causes: interruption (preemption/other cores), instruction reordering by compiler and CPU, and memory-ordering effects of the cache/memory system. A critical operation must be made *atomic*.

**Synchronization primitives:** mutex (OS object, may sleep — expensive under contention), critical section / futex-style lightweight locks (spin briefly, then sleep), spin locks (busy-wait; good for very short critical sections, use a pause instruction), reader-writer locks, condition variables (wait for a predicate while releasing the mutex; always re-check the predicate — spurious wakeups), semaphores (counting; producer/consumer), events.

**Lock-based pitfalls:** deadlock (circular wait — avoid via global lock ordering), livelock, starvation, priority inversion (low-priority thread holds lock a high-priority one needs — use priority inheritance or avoid sharing). Dining philosophers illustrates all of these. Rules of thumb: global lock ordering, transaction-style algorithms (prepare privately, commit atomically), minimize contention (per-thread data, then merge), document thread-safety contracts.

**Lock-free programming:**
- Progress guarantees: blocking < obstruction-free < lock-free (some thread always progresses) < wait-free (every thread progresses).
- Atomic RMW instructions: test-and-set, exchange, compare-and-swap (CAS), load-linked/store-conditional (LL/SC), fetch-and-add. Aligned word-sized loads/stores are usually atomic on their own.
- Compiler barriers prevent compiler reordering; memory fences prevent CPU reordering. Use acquire semantics on reads that "take" ownership and release on writes that "publish"; sequentially consistent when in doubt. Strongly ordered CPUs (x86) still reorder stores after loads; weakly ordered (ARM) reorder much more.
- Use `std::atomic<T>` with explicit `memory_order` rather than `volatile` (volatile is *not* a synchronization tool).
- Watch for the ABA problem in CAS loops (use tagged pointers/counters) and for safe memory reclamation (hazard pointers, epochs).
- A correct spin lock: CAS/exchange with acquire to lock, store with release to unlock, pause in the spin, optional scoped lock guard; can be made reentrant with an owner thread id + count.
- Lock-free is hard to get right — prefer it only for well-understood structures (SPSC queues, MPMC ring buffers, atomic counters, free lists), and test under stress on weakly-ordered hardware.

**SIMD:** SSE/AVX (x86) and NEON (ARM) registers hold 4–16 lanes. Vectorize loops over SoA data; handle remainders; dot products are best done four-at-a-time across objects rather than horizontally within one vector; transpose AoS→SoA when needed; use masks/select (vector predication) instead of branches. Alignment matters for loads. Let compilers auto-vectorize where they can, but verify the assembly.

**GPGPU:** compute kernels run over a grid of threads organized into thread groups (warps/wavefronts of 32/64 lanes executing in lockstep — divergence serializes). Share data through group-shared memory; minimize CPU↔GPU sync. Tensor cores accelerate matrix ops for ML (upscaling, denoising, animation, inference).

**Job systems (the standard multicore engine design):** a pool of worker threads (≈ one per core) pulls small jobs from queues. Jobs declare dependencies via counters/fences; waiting jobs should yield (fibers make this cheap) rather than block a worker. Alternatives and their problems: one thread per subsystem (doesn't scale, load imbalance), fork/join scatter-gather (good for data-parallel loops, poor at irregular work). Pipeline frames: e.g. game logic for frame N while rendering N−1 and GPU executes N−2 — requires double-buffered or copied state at the hand-off.

## 4. 3D Math for Games

- Points vs direction vectors (w = 1 vs w = 0 in homogeneous coordinates). Know your handedness and up-axis conventions; mismatches between DCC tools and engine are a classic export bug.
- Vector ops: add/sub, scale, magnitude, normalize, dot (projection, angle test, front/behind, plane distance), cross (normals, perpendiculars; direction depends on handedness). Lerp between points/vectors.
- Matrices: 4×4 affine transforms (rotation/scale in 3×3, translation in the 4th row/column). Know whether your library uses row vectors (v·M, transforms concatenate left-to-right) or column vectors (M·v, right-to-left). Inverse of a pure rotation is its transpose; of an orthonormal affine transform is cheap. Determinant sign flips indicate mirroring.
- Coordinate spaces: model/local → world → view/camera → clip → NDC → screen. Change of basis matrices built from basis vectors. Transform normals by the inverse-transpose when non-uniform scale is present.
- Storage: be explicit about row-major vs column-major layout in memory vs math convention (they are separate choices); match the GPU/shader convention.
- Quaternions: unit quaternions represent rotations compactly (4 floats), interpolate smoothly, avoid gimbal lock. Rotate vectors via q·v·q⁻¹; concatenate by multiplication (order matters). q and −q are the same rotation — negate one before blending if the dot product is negative. LERP+normalize (nlerp) is cheap and fine for small angles/animation blending; SLERP gives constant angular velocity.
- Rotation representations: Euler angles (intuitive, gimbal lock, poor interpolation); 3×3 matrices (fast to apply, 9 floats, drift); axis-angle (compact, intuitive, poor interpolation); quaternions (best for interpolation and storage); SRT/SQT (scale + quaternion + translation — ideal for animation joints and blending); dual quaternions (rigid transforms; better skinning without "candy-wrapper" collapse). A rotation has 3 degrees of freedom regardless of representation.
- Geometric primitives: lines/rays/segments (parametric), spheres (center + radius — cheapest bounds), planes (normal + distance; point-plane test via dot), AABBs (cheap, axis-aligned, refit on rotation), OBBs (tighter, costlier tests), frusta (six planes; for culling), convex polyhedra as plane sets.
- RNG: LCGs are fast but low quality; Mersenne Twister is high quality but large state; xorshift/KISS-family are small and fast; PCG has excellent statistical quality with tiny state. Seed explicitly for reproducibility; use separate streams per system.

## 5. Engine Support Systems

**Startup/shutdown:** don't rely on C++ static initialization order across translation units (it's unspecified). Use manager singletons with explicit `startUp()`/`shutDown()` called in a known order from main, shutting down in reverse. Simple and debuggable beats clever dependency graphs.

**Memory management:**
- *Stack allocator*: bump pointer + markers to roll back; perfect for level-lifetime data. *Double-ended stack*: e.g. persistent data from the bottom, temporary from the top.
- *Pool allocator*: fixed-size blocks; free list threaded through the free blocks themselves; O(1) alloc/free; ideal for many same-size objects.
- *Aligned allocation*: over-allocate, align up, store the adjustment in the byte(s) before the returned pointer for free.
- *Single-frame allocator*: reset every frame; for temporaries. *Double-buffered allocator*: data survives one extra frame (useful for cross-frame or GPU-consumed data).
- *Fragmentation*: avoid via stack/pool allocators, or defragment with *relocatable memory* — requires handles or pointer fix-up (track pointers into moved blocks); amortize by moving a few blocks per frame.
- Track allocations per subsystem/tag for budgets and leak detection.

**Containers:** arrays, dynamic arrays, linked lists, stacks, queues, deques, priority queues, trees, binary search trees, heaps, dictionaries/hash tables, sets, graphs. Choose by access pattern and big-O *and* cache behavior — a linear scan of a small contiguous array often beats a tree or list. Iterators abstract traversal (beware invalidation). Building custom containers is justified for control over memory, alignment, debug features, and avoiding hidden allocations. Dynamic arrays grow geometrically; reserve up front. Hash tables: open addressing (cache-friendly; probing strategies, tombstones) vs chaining; good hash functions (and fast, non-cryptographic ones) matter.

**Strings:** avoid string manipulation at runtime — slow, allocating. Use *hashed string IDs* (e.g. 32/64-bit hash of a name, often computed at compile time) for identifiers; keep a debug-only table to map IDs back to text; watch for collisions (detect in tools). Know encodings: ASCII, UTF-8 (variable length, ASCII-compatible), UTF-16, UTF-32. Localization: never hard-code user-visible text; look up through a string database keyed by ID; handle variable text length, right-to-left, font coverage, voice-over, and per-locale formatting.

**Configuration:** text config files, command-line args, platform registries, per-user options (stored in the user's profile/save area), and per-object tunables exposed to designers. Support live tweaking in development builds.

## 6. Resources and the File System

- *File system wrapper*: path normalization across platforms, synchronous and asynchronous I/O, buffered vs unbuffered access, archives/pack files to reduce seeks and file-open overhead, and decompression on load (fast-SSD consoles can decompress in hardware — design formats around large sequential reads).
- *Async I/O*: requests with priorities and callbacks/completion flags, serviced by an I/O thread; never block the main thread on disk.
- *Resource manager responsibilities*: one copy of each resource in memory; unique IDs (usually derived from asset path → GUID/hash); lifetime management (reference counting or level/chunk-scoped lifetimes); handling composite resources and cross-references; post-load initialization; memory placement.
- *Resource registry*: map from ID to loaded resource; load on demand in development, but preload per level/chunk in shipping.
- *Memory for resources*: load into stack-like level heaps for whole-level lifetimes, or fixed-size chunk pools (e.g. many 512 KiB chunks) to avoid fragmentation when streaming — accept some internal waste in the last chunk of a file.
- *Cross-references between resources*: store GUIDs or offsets on disk, not raw pointers. With *in-place loading*, the file is a memory image with a pointer fix-up table converting offsets to pointers after load (and C++ objects need placement-new for vtables).
- *Offline side*: resource database, ACP with dependency tracking, deterministic builds.

## 7. The Game Loop and Real-Time Simulation

- Basic loop: poll input → update game state → render → present, repeat. Architectural styles: OS message pumps (process all pending messages, then a frame), callback-driven frameworks (engine owns the loop; you override hooks), event-based updating.
- *Timelines*: real time (from the high-resolution timer), game time (can pause, slow, speed up, single-step), local timelines (per animation/clip), all mappable to each other.
- *Frame time*: Δt from the previous frame is simple but lags; averaging over several frames smooths; *governing* (fixed target rate with sleeps/waits) gives stable Δt; v-sync caps to display refresh.
- Measure time as 64-bit integer cycles/ticks; convert to float seconds only for small deltas (32-bit float loses precision for long absolute times).
- *Breakpoints*: when Δt is huge (paused in debugger), clamp it to a nominal frame time so simulation doesn't explode.
- Fixed-timestep simulation with an accumulator (`while (acc >= dt) step(dt)`) plus render interpolation gives deterministic, stable physics while rendering at any rate. Cap steps per frame to avoid the spiral of death.
- *Multicore game loops*: decompose into jobs; pipeline subsystems across frames; synchronize at well-defined points.

## 8. Human Interface Devices (Input)

- Access via polling (most common for gamepads), interrupts, or wireless protocols (latency, battery, reconnection).
- Input types: digital buttons (bitmask per frame), analog axes/triggers (normalized float), relative axes (mouse deltas), accelerometers/gyros (orientation — fuse and filter), cameras/body tracking, touch.
- Outputs: rumble, force feedback, haptics (high-definition actuators), adaptive triggers, controller speakers/LEDs.
- *Engine HID system requirements*: dead zones (radial dead zones for sticks, not per-axis squares, plus outer saturation), low-pass filtering of noisy analog signals, *edge detection* (pressed = changed & down; released = changed & up — computed from previous and current bitmasks), chords (multiple buttons within a tolerance window), sequences/gestures (state machine with timing windows — e.g. rapid tapping, rotations), multiple controllers for multiple players (map device→player, handle disconnect/reconnect), cross-platform abstraction, remapping (logical actions instead of physical buttons; accessibility), context-sensitive controls (same button, different action based on state), and disabling inputs (masks during cinematics, etc. — prefer masking at the action layer over hacking the device layer).

## 9. Debugging and Development Tools

- Logging: printf-style with verbosity levels and channels (filterable per subsystem), mirrored to file; crash reports with call stacks, build info, current level, player position, memory stats, and a screenshot.
- Debug drawing API: lines, spheres, boxes, arrows, text in world/screen space, with color, depth-test toggle, and duration (one frame vs N seconds). Callable from anywhere, cheap, compiled out in shipping.
- In-game menus to toggle features and tweak values; in-game console for commands; debug free camera with game paused (simulation frozen but camera and rendering live); single-stepping frames; cheats (invincibility, teleport, give items).
- Screenshots and movie capture (high-res, timestamped, hide debug UI).
- In-game profiling: hierarchical scoped timers (macro instruments a scope; results aggregated into a per-frame tree), per-thread timelines, frame-over-frame graphs, export to spreadsheet/trace format. GPU timing via timestamp queries.
- Memory stats per subsystem/allocator, leak detection, low-memory warnings in dev kits with more RAM than retail.

## 10. Rendering

**Foundations:** the rendering problem is computing, for each pixel, the light arriving at a virtual camera from the scene. Light has wavelength/energy; human vision and cameras sample it with three color channels; color spaces (linear vs sRGB gamma-encoded; do lighting in linear space), HDR vs LDR.
- Scene description: virtual camera (position, orientation, FOV, near/far planes), geometry (triangle meshes with indexed vertices; strips/fans), materials (shader + textures + parameters), lights.
- Vertex attributes: position, normal, tangent/bitangent, UVs, colors, skinning weights/indices. Pack and quantize them.
- *Coordinate transformations*: model→world→view→clip via model, view and projection matrices. Projection: perspective (FOV, aspect, near/far; nonlinear depth — use reversed-Z with a float depth buffer for precision) or orthographic.
- *Rasterization*: triangle setup, coverage/scan conversion, attribute interpolation (perspective-correct), fragment shading.
- *Depth test/write* resolves visibility; z-fighting from depth precision; depth pre-pass reduces overdraw.
- *Transparency*: alpha blending requires sorting back-to-front and usually no depth write; alternatives — alpha test/cutout, order-independent transparency, dithering + TAA.
- *Antialiasing*: SSAA, MSAA (multiple coverage samples, shaded once — doesn't fix shader aliasing), post-process AA (FXAA/SMAA), temporal AA (jittered projection + history reprojection; ghosting trade-offs), ML upscalers (DLSS/FSR/XeSS-class).
- *Textures*: diffuse/albedo, normal, roughness/metalness, AO, emissive, etc.; mipmaps (avoid aliasing, improve cache); filtering (point, bilinear, trilinear, anisotropic); block compression (BC1–7/ASTC); texel density consistency.

**GPU pipeline and APIs:** logical stages — input assembly → vertex shader → (tessellation/geometry or mesh/amplification shaders) → rasterizer → pixel/fragment shader → output merger (depth/stencil/blend). High-level APIs (older D3D/OpenGL) hide resource management; low-level APIs (D3D12, Vulkan, Metal, console APIs) expose command buffers, explicit memory, barriers and pipeline state objects for lower CPU overhead and multithreaded command recording. Devices, device contexts/command lists, immutable pipeline state, resources (buffers, textures, views/descriptors). Shader programming: HLSL/GLSL/MSL, constant buffers, samplers, compile offline to bytecode; manage permutations carefully (explosion of variants).

**Application stage (CPU side):**
- *Visibility*: frustum culling with bounding volumes; occlusion culling (precomputed PVS, portals, occluder geometry, hierarchical-Z / GPU-driven occlusion); LOD (discrete LODs with hysteresis, impostors; virtualized micro-polygon geometry with cluster LOD and streaming).
- *Sorting*: sort opaque draws by render state (minimize state changes) and/or front-to-back (reduce overdraw) — often encode both in a sort key; transparent back-to-front.
- *Scene graphs/spatial structures*: quadtrees/octrees, BSP trees, portals, BVHs — choose based on world type (indoor vs open). Keep them separate from the gameplay object hierarchy.
- GPU-driven rendering: culling and draw generation on GPU via compute + indirect draws.

**Geometry and effects:** skinning on GPU (matrix palette); bump/normal mapping, parallax (occlusion) mapping, displacement via tessellation; terrain (heightfield clipmaps/geometry clipmaps, chunked LOD, texture splatting/virtual texturing, holes for caves); billboard/card effects (foliage, distant objects); particle systems (emitters, simulation on GPU, sorting, soft particles, lit particles, flipbooks); decals (projected onto geometry; deferred decals into G-buffer); water (normal-mapped waves, FFT/Gerstner, reflection/refraction, foam, flow maps).

## 11. Lighting and Post-Processing

**Theory:**
- Light interacts with matter by reflection (specular, diffuse/scattering), transmission/refraction, and absorption; participating media (fog, smoke, skin) scatter and absorb in volume. Direct vs indirect illumination; local vs global illumination.
- Radiometry: radiant flux (power), irradiance (power per area arriving), radiant intensity (power per solid angle), radiance (power per area per solid angle — what a camera pixel measures; constant along a ray in vacuum).
- *Rendering equation*: outgoing radiance = emitted + ∫ over hemisphere of BRDF × incoming radiance × cos θ. Every real-time technique approximates parts of this integral.
- *BRDF*: ratio of reflected radiance to incident irradiance; physically plausible BRDFs are energy conserving and reciprocal. Lambert for diffuse; microfacet specular (Cook-Torrance with a normal distribution like GGX, a geometry/shadowing term, and Fresnel). Fresnel: reflectance rises toward grazing angles (Schlick's approximation); metals vs dielectrics (metalness workflow).
- Photometric units (lumens, lux, nits) let artists use real-world light values; physical camera exposure.

**Rasterization-era techniques:**
- Simple local illumination: point/spot/directional/area lights with attenuation; ambient term.
- Image-based lighting: environment maps (prefiltered for roughness), irradiance from spherical harmonics.
- Static lighting baked into lightmaps; dynamic objects lit by light probes (SH or similar) placed through the level; probe interpolation and leaking issues.
- Reflections: cube maps (local, parallax-corrected), screen-space reflections, planar reflections, ray-traced reflections.
- Shadows: shadow mapping (depth from light; bias vs acne vs peter-panning; PCF/PCSS for soft edges; cascaded shadow maps for directional lights; cube maps for point lights), shadow volumes (stencil, sharp), contact shadows.
- Ambient occlusion: baked AO, SSAO/HBAO/GTAO, ray-traced AO.
- Caustics, subsurface scattering (screen-space blur for skin, diffusion profiles), emissive surfaces, precomputed radiance transfer.
- *Deferred rendering*: G-buffer (albedo, normal, roughness/metal, depth), lighting in screen space — decouples lights from geometry; costs bandwidth, MSAA and transparency are hard. Forward+/clustered forward: bin lights into screen tiles/3D clusters then shade forward; supports MSAA and varied materials. Visibility buffer approaches reduce G-buffer bandwidth.
- Skies, clouds and volumetrics: analytic or precomputed atmospheric scattering, raymarched volumetric clouds and fog (froxel grids).

**Ray tracing and global illumination:**
- Radiosity (diffuse interreflection between patches, mostly offline/baked).
- Monte Carlo integration: estimate the rendering integral by random sampling; error falls as 1/√N. Variance reduction: importance sampling (sample BRDF or lights), multiple importance sampling, stratified/low-discrepancy sequences, next-event estimation, Russian roulette.
- Practical real-time ray tracing: hardware acceleration structures (BLAS per mesh, TLAS per scene; refit vs rebuild), few samples per pixel + temporal accumulation + denoising, hybrid pipelines (raster primary visibility, RT for shadows/reflections/GI), probe-based dynamic GI (ray-traced probe grids), budgets per effect.

**Post-processing:** HDR rendering with tone mapping (exposure/eye adaptation, filmic curves) to the display range; bloom, motion blur (per-object velocity buffers), depth of field, color grading via LUTs, vignette, chromatic aberration, film grain, upscaling. Overlays/UI render after post (2D HUD, text, 3D-in-world UI).

**Tools:** DCC → material editors (node graphs compiled to shaders; manage permutations), ACP for meshes/textures/shaders, GPU capture tools (PIX, RenderDoc, console GPU profilers) to inspect draws, state, timings and bottlenecks.

## 12. Animation Systems

**Techniques:** cel/sprite animation; rigid hierarchical (pieces parented — cracks at joints); per-vertex animation and morph targets (blend shapes, e.g. facial); skinned animation (mesh vertices bound to a skeleton) — the dominant approach. All are forms of data compression of motion.

**Skeleton:** array of joints, each with a parent index (parent precedes child so a single forward pass computes global poses), name/ID, and inverse bind pose matrix.

**Poses:** bind pose (pose the mesh was bound in); local pose = joint transforms relative to parent (SQT — store and blend these); global/model-space pose = concatenation up the hierarchy. Skinning matrix for joint j = global pose of j × inverse bind pose of j; the set of these is the *matrix palette* sent to the GPU.

**Clips:** sampled poses over a *local timeline* (normalized or in seconds; playback rate, looping, reversal). A *global timeline* lets clips be synchronized (start time, rate, time-scale); compare local vs global clocks for synchronization of multiple characters/objects. Data format: per-joint channels of SQT samples; *continuous channel functions* interpolate between samples. *Metachannels* carry events (footsteps, sound/particle triggers), and arbitrary curves (e.g. weapon IK weight, camera data). Relationship: many meshes can share a skeleton; many clips target one skeleton; retargeting maps clips between skeletons.

**Skinning:** each vertex has up to N (often 4) joint indices + weights summing to 1. Linear blend skinning: v' = Σ wᵢ · Mᵢ · v. Artifacts (volume loss, candy-wrapper twisting) addressed with helper/twist joints or dual-quaternion skinning.

**Blending:**
- Lerp blending of local poses: lerp translations and scales, nlerp/slerp rotations (watch quaternion sign). Uses: cross-fades between clips (smooth vs frozen transitions; ease curves), directional locomotion blends, speed blends.
- Complex lerp blends: generalized 1D blend spaces; 2D blends via bilinear or barycentric (triangulated) interpolation.
- Partial-skeleton blending with per-joint masks (e.g. upper-body aim over lower-body locomotion) — beware unnatural disconnects.
- Additive blending: difference clip = source − reference; added on top of any base pose (breathing, recoil, aim offsets, leaning). Works best with small motions on similar bases.
- Synchronize phases (e.g. foot plants) across blended locomotion clips.

**Post-processing of poses:** procedural animation (look-at, procedural recoil, secondary motion/jiggle); inverse kinematics (analytic two-bone IK, CCD, FABRIK, full-body solvers); rag dolls (physics-driven bodies mapped to joints; powered rag dolls blend animation and physics).

**Compression:** omit constant channels (e.g. scale), quantize (e.g. quaternion components to 16 bits; smallest-three encoding), lower sample rates or remove redundant keys, curve fitting (splines), wavelet compression; stream clips and load selectively by context. Error should be measured in world/end-effector space, not per channel.

**Animation pipeline at runtime:** clip decompression and pose extraction → blending → global pose generation → post-processing (IK, physics) → recompute global pose → matrix palette → GPU skinning. Run on jobs, many characters in parallel; LOD the animation work (update rate, joint count) by distance.

**Action state machines (ASMs):** states contain blend trees (clip nodes, lerp/additive nodes, n-ary blends); transitions specify source/destination, type (cross-fade style, duration, ease curve), conditions, and optional transitional states; control parameters (speed, direction, aim angles) drive blend weights. Layered state machines (full-body base layer + upper-body/additive/partial layers). Data-driven specification lets animators author graphs without code.

**Constraints:** attachments (weapon to hand via attach point with offset); interobject registration (two characters interacting share a reference locator so paired animations line up); grabbing and hand IK to correct contact; motion extraction (root motion: extract character movement from the reference/root joint so gameplay moves the capsule) and foot IK to plant feet on uneven ground; look-at, cover registration, etc.

**Motion matching:** ASMs grow combinatorially complex; motion matching replaces hand-built transitions with a search. Build a database of animation frames with feature vectors (current pose features like foot positions/velocities, and future trajectory positions/directions). Every N frames, compute the desired feature vector from current pose + player-intended trajectory, find the lowest-cost frame (weighted, normalized feature distance; accelerate with KD-trees, clustering, SIMD brute force, or learned models), and blend to it (inertialization avoids double-evaluation cost). Requires lots of unstructured mocap ("dance cards"), careful feature weighting, and tags to restrict searches by gameplay state.

## 13. Collision and Rigid-Body Dynamics

**Should you use physics?** Physics enables destruction, ragdolls, vehicles, ropes, cloth, emergent play — but it costs determinism, controllability, network sync and design predictability. Many games use collision queries everywhere but physics-driven motion selectively. Middleware: Havok, PhysX, Bullet, Jolt, ODE; abstraction layers rarely survive contact with real requirements.

**Collision system:**
- *Collidables*: shape + transform (+ user data back to the game object). The collision world holds them separately from game objects for cache-efficient queries.
- *Shapes*: intersection, contact (contact points, normals, penetration depth), convexity (convex shapes enable fast general algorithms), union/compound shapes.
- *Primitives*: sphere, capsule, AABB, OBB, discrete oriented polytopes, arbitrary convex hulls, triangle meshes (static world; concave), heightfields, compounds.
- *Testing*: analytic tests per primitive pair (sphere-sphere, etc.); separating axis theorem for convex polytopes; GJK (with EPA for penetration depth) for general convex shapes via Minkowski difference and support functions. Moving bodies: tunneling → swept shapes, continuous collision detection / time of impact (conservative advancement, ray-cast against Minkowski sum).
- *Performance*: temporal coherence (cache results between frames), spatial partitioning; broad phase (sweep-and-prune on sorted AABB intervals, BVHs, grids) → midphase (hierarchies within compound/mesh shapes) → narrow phase.
- *Queries*: ray casts (first hit, all hits, closest), shape casts (swept capsule for character movement and cameras), overlap tests (phantoms/triggers), closest-point queries; batch them and run them asynchronously as jobs.
- *Filtering*: collision layers/groups with bit masks, per-pair rules, callbacks; materials per shape/triangle (friction, restitution, sounds, particles).

**Rigid-body dynamics:**
- Classical Newtonian mechanics; units must be consistent (SI); rigid bodies (no deformation), center of mass.
- Linear dynamics: force = mass × acceleration; integrate to velocity and position. Numerical integration: explicit Euler (unstable), semi-implicit/symplectic Euler (standard in games — update velocity then position), Verlet (good energy behavior), RK4 (accurate, expensive). Fixed timesteps for stability.
- Angular dynamics: in 2D a scalar; in 3D the inertia tensor (store in body space, transform to world), angular momentum, torque, angular velocity; integrate orientation as a quaternion and renormalize.
- *Collision response*: impulse-based — compute impulse along the contact normal using relative velocity, coefficient of restitution and effective masses (including rotational terms); friction (Coulomb cone/pyramid; static vs dynamic); resolve penetration with position correction or Baumgarte stabilization; penalty methods as an alternative.
- *Constraints*: point-to-point, hinge, prismatic, wheel, ragdoll cone-twist, ropes/chains, breakable constraints, motorized/powered constraints; solved iteratively (sequential impulses / projected Gauss-Seidel), more iterations = stiffer but costlier.
- *Controlling bodies*: gravity, applied forces/impulses, kinematic (key-framed) bodies that push dynamic ones but aren't pushed back, phantoms, contact callbacks; sleeping/deactivation of resting bodies and simulation islands for performance.
- *Physics step order*: forces/torques → integrate → collision detection → constraint/contact solve → update transforms; with substeps as needed.

**Integrating physics into the game:**
- Link game objects to bodies as: fixed (no body / static), game-driven (kinematic; animation or gameplay moves it), or physics-driven (game reads its transform from the body). Ragdolls switch between these.
- Update ordering: game logic that drives kinematic bodies → physics step → game logic that reads results (post-physics) → animation/rendering; use an accumulator for fixed-step physics and interpolate transforms for rendering. Run collision queries at known points in the frame (or double-buffer the collision world) so results are consistent.
- Character controllers: kinematic capsules with sweep-and-slide, step-up, slope limits, ground snapping — rarely fully physics-driven.
- Advanced: soft bodies, cloth, ropes/hair, fluids, destruction (pre-fractured meshes, Voronoi fracture), vehicles (raycast wheels, tire models), GPU physics.

## 14. Audio

**Physics of sound:** pressure waves; amplitude, frequency, wavelength, phase; perceived loudness on a logarithmic scale — decibels (sound pressure level; doubling distance from a point source loses ~6 dB under the inverse-square law); frequency response of human hearing; propagation effects — attenuation with distance and air absorption (high frequencies fall off faster), reflection, diffraction around obstacles, interference, the Doppler effect. Position perception: interaural time and level differences, head-related transfer functions (HRTF) for elevation and front/back cues.

**Signals and systems:** continuous vs discrete signals; manipulations (time shift, scale, reflection); linear time-invariant (LTI) systems are fully characterized by their impulse response, and output = input convolved with the impulse response (the basis of convolution reverb). Fourier transform moves between time and frequency domains; filters (low-pass, high-pass, band-pass, EQ) are easiest to reason about in the frequency domain; FFT makes this cheap.

**Technology:** analog chain (microphones, amplifiers, speakers); digital audio — sampling rate (Nyquist: sample at > 2× highest frequency; 44.1/48 kHz), bit depth (16/24-bit, or float internally), PCM; codecs (ADPCM, Vorbis, Opus, platform codecs) trade CPU for memory; speaker layouts (stereo, 5.1, 7.1, Atmos/object-based), headphones with binaural rendering.

**3D sound rendering:**
- Model the audio world: sound emitters (position, orientation, cones), a listener (usually camera or player head — choose deliberately), environment/reverb zones, obstacles.
- Distance-based attenuation with min/max radii and designer-tuned falloff curves; frequency-dependent attenuation.
- Pan: compute gain per speaker from direction (constant-power pan laws; VBAP for multi-speaker); spread for large sources; HRTF for headphones.
- Propagation: occlusion (fully blocked — muffled and quieter), obstruction (direct path blocked, reverb not), exclusion (direct path clear, reverb path blocked) — usually estimated with ray casts; portal/room-based propagation for indoor spaces; reverb via early reflections + late reverb (zone presets or geometry-driven); Doppler pitch shift from relative velocity (clamped to avoid artifacts).

**Audio engine architecture:**
- Processing pipeline: voices (playing sound instances: decode/resample, pitch, per-voice filters and DSP) → submix buses (e.g. SFX, dialog, music, ambience; effects like reverb, compression) → master mixer → master output bus (final limiter, format conversion) → hardware.
- Concepts: sound cue/event (designer-facing; can pick random variations, layers, parameters), voice, bus, sends (dry/wet), parameters/RTPCs driving volume, pitch and effects.
- *Voice management*: hard limits on simultaneous voices; priority, distance and audibility determine which play; virtual voices keep time/position but don't render; voice stealing rules.
- Implementing buses: graph of nodes processed per audio buffer on a dedicated high-priority thread/job; lock-free command queues from game thread to audio thread.
- *Asset management*: sound banks loaded per level/context; stream long sounds (music, dialog) from disk; keep short frequently-used sounds resident; compressed in memory, decompress on play.
- *Mixing the game*: buses with ducking/side-chaining (dialog ducks music), mix snapshots/states for game situations, loudness targets, dynamic range control, consistent levels across platforms.
- Middleware: Wwise, FMOD, platform audio APIs — they supply authoring tools that let sound designers work independently.
- Game-specific features: split-screen (multiple listeners — choose nearest listener per emitter or mix carefully), character dialog (lines, variations, priorities, interruptions, subtitles, lip-sync, localization), music (state-based interactive music, stingers, horizontal re-sequencing and vertical layering, beat-synchronized transitions).

## 15. Gameplay Foundation Systems

**Anatomy of a game world:** static elements (terrain, buildings — usually baked, cheap) and dynamic elements (characters, vehicles, pickups, triggers — game objects). The world is divided into *chunks* (levels/regions/cells) for loading and authoring. High-level game flow: a sequence of states/objectives (menus, missions, cutscenes, checkpoints), often a graph.

**Game object models:** the "game object model" is the set of language features, conventions and runtime systems used to represent game entities.
- *Tool-side vs runtime model* may differ (designers see "objects with properties"; runtime may store components or tables).
- *Object-centric architectures*: monolithic class hierarchies become deep, fragile and "bubble up" functionality to the root (the "diamond" and "everything inherits from Actor with 200 virtuals" problems). Fix with *composition*: a GameObject owns components (transform, mesh, physics, AI, script). Generic components with a common interface simplify ownership; pure component models (no game object class, just IDs) push toward entity-component-system (ECS).
- *Property-centric architectures*: an object is just an ID; properties live in tables keyed by ID (like a database; struct-of-arrays). Good for data-driven design, memory layout and batch processing; harder to reason about behavior, which lives in property "behaviors" or scripts.
- ECS today: entities = IDs; components = plain data stored densely (archetype tables or sparse sets); systems = functions iterating over component sets. Great cache behavior and parallelism; costs: structural changes, cross-entity relationships, debugging, and gameplay code that wants object-oriented thinking.

**Data-driven engines and the world editor:** designers place and configure objects; the editor offers object placement and transforms, property grids, prefabs/templates, layers, undo/redo, live preview/play-in-editor, terrain and spline tools, integrated asset browsing and dependency tracking. Cost of data-driven-ness must be justified by iteration speed.

**World chunk data formats:**
- Binary object images (load memory images directly; fast but fragile across code changes — needs pointer fix-ups and version discipline).
- Serialized object descriptions (text/binary with versioning; robust; slower) — often a reflection/type system drives serialization.
- *Spawners*: lightweight descriptions (type + property key/values) used to create objects at runtime; *type schemas* define each type's properties, defaults and inheritance so the editor and runtime agree; default values keep data small.

**Loading and streaming:**
- Simple level loading (load screen, unload everything, load next).
- Air locks: a small, always-loaded area (elevator, corridor) hides loading of the next chunk.
- World streaming: chunks load/unload asynchronously based on player position/predicted travel; uses fixed-size memory blocks to avoid fragmentation; LODed world data; priorities for what's needed soonest; handles for references across chunks.
- Memory management for object spawning: per-type pools, small-object allocators, or relocatable heaps; budgets per chunk.
- Saved games: checkpoint saves (just the minimal state) vs save-anywhere (serialize all dynamic objects — needs robust IDs and versioning); save data should be compact, versioned, and tolerant of patches.

**Object references and queries:**
- Raw pointers are fast but dangle when objects die or relocate. Smart pointers (shared/weak) handle lifetime but add overhead, can create cycles, and resist relocation.
- *Handles* (recommended): an index into a handle table plus a generation/unique ID; dereferencing checks the generation, so stale handles safely return null; objects can be relocated by updating the table.
- Queries: find by unique ID (hash map), by type (per-type lists), within a radius/region (spatial hash, grids, or the collision system), ray casts; cache query results; prefer subsystems that already maintain spatial structures.

**Updating game objects in real time:**
- The naive approach (each object updates itself, calling into animation/physics/rendering immediately) breaks: poor cache behavior, no batching, and order-dependent bugs.
- *Batched updates*: each engine subsystem updates all its components in one pass.
- *Phased updates*: give objects multiple hooks per frame (pre-animation, post-animation, post-physics, pre-render) around the subsystem batch updates so gameplay can feed inputs and read outputs at the right time.
- *Interobject dependencies*: an object attached to another must update after its parent. Use *buckets* (update ordered groups: vehicles before riders before held weapons) or dependency graphs.
- *Object state consistency*: during an update, some objects are already at frame N while others are still at N−1 ("one-frame-off" bugs). Mitigations: read only previous-frame snapshots (state caching/double-buffering), time-stamping state, and clear rules for when queries are valid.

**Concurrency in the game object model:** run subsystems (animation, physics, audio, rendering) as jobs; write gameplay in an asynchronous style (kick work, consume results later rather than blocking); determine job dependencies and the available degree of parallelism; parallelize the object model itself by bucket (independent objects update concurrently), with locks or ownership rules for cross-object interactions (e.g. message queues instead of direct mutation).

**Events and message passing:**
- Statically typed function calls (`OnExplosion()` virtual on every object) don't scale — every event type touches base classes.
- Encapsulate events as objects: a type (enum or hashed string ID — string IDs are extensible by data but need collision care) plus arguments (fixed structs per type, or variant key-value lists for data-driven events).
- Event handlers: a single `onEvent(Event&)` with dispatch on type, or registered callbacks; unpacking arguments safely (typed accessors, defaults).
- *Chains of responsibility*: forward unhandled events (to parent, to components, to the level) until consumed.
- *Registering interest*: subscribers per event type avoid broadcasting to everyone.
- *Queued vs immediate*: queuing enables deferred delivery (time-stamped, "deliver in 2 seconds"), better cache behavior and thread safety, but costs memory (copy arguments, deep-copy variable data) and debuggability (no call stack). Immediate sending risks deep call stacks, reentrancy and modifying containers during iteration — and handlers may observe partially updated state.
- Data-driven events let designers wire sources to targets in the editor (e.g. trigger volume → door open), sometimes via visual graphs.

**Scripting:**
- Data-definition languages (configuration, schemas) vs runtime scripting languages (behavior).
- Characteristics: interpreted vs compiled to bytecode vs JIT, VM-based, dynamically typed, reflective, lightweight, embeddable, with good native interop; garbage collection behavior matters for frame-time spikes.
- Common choices: Lua (tiny, fast, easy to embed), Python (rich ecosystem, heavier), C#/managed VMs, custom languages, visual scripting graphs (Blueprint-style) for designers.
- Architectures: script callbacks from native code, script-defined event handlers, scripted components extending native objects, objects fully defined in script, script-driven high-level game flow.
- Runtime features: native function binding (expose engine APIs carefully), reference game objects through handles (not raw pointers), hot reload for iteration, support for *waiting* (coroutines/threads in script — "wait for 2 seconds", "wait until door opens") with a scheduler, multithreading rules, debugging and profiling tools. Keep heavy computation in native code.
- High-level game flow: mission/objective state machines, checkpoints, triggers, cinematics sequencing.

## 16. Other Systems Worth Knowing

- Movie playback (decoder integration, audio sync, streaming).
- Multiplayer networking: client-server vs peer-to-peer; authority; state replication vs lockstep/deterministic simulation; client-side prediction, server reconciliation, interpolation of remote entities, lag compensation for hit detection; bandwidth budgets, delta compression, relevancy.
- Player mechanics (character controllers, traversal, combat), cameras (follow, look-at, rail, first-person, collision avoidance, smoothing with springs, camera blending and cinematic cameras), AI (perception, navigation meshes and pathfinding, steering, decision-making with FSMs, behavior trees, utility AI, GOAP/planners), and other game systems (inventory, weapons, vehicles, UI, save systems, achievements).

## Review checklists

**Performance-sensitive engine code**
- Does the hot loop touch contiguous memory? Any pointer chasing, virtual calls, or `std::map`/`std::list` in the hot path?
- Any heap allocations per frame? Strings built at runtime? Hidden copies?
- Is data laid out by access pattern (SoA, hot/cold split, padding/false sharing considered)?
- Can the work be batched, vectorized, or turned into jobs? Is it done at the right frequency (every frame vs on change vs amortized)?
- Could the tool chain precompute it?

**Concurrency**
- What data is shared, who writes it, and what synchronizes it? Are lock orderings global and documented?
- Are atomics used with correct memory orders (not `volatile`)? ABA and memory reclamation handled?
- Do jobs block workers? Are frame hand-offs double-buffered?

**Gameplay/object code**
- Are references to other objects handles (safe if the target dies)? Are update dependencies expressed (buckets/phases)?
- Does any code read state that may be from the wrong frame? Are events sent immediately while iterating containers?
- Is behavior data-driven where designers need to iterate, and validated in tools?

**Math/animation/physics**
- Consistent handedness, units, row/column conventions? Normals transformed with inverse-transpose under non-uniform scale?
- Quaternion sign handled before blending? Rotations renormalized?
- Physics on a fixed timestep with interpolation? Δt clamped after breakpoints/hitches? Tunneling addressed for fast objects?

## Common pitfalls and their fixes

| Symptom | Likely cause | Fix |
|---|---|---|
| Physics jitter or explosions at low frame rate | Variable Δt fed to the solver | Fixed timestep + accumulator + interpolation; clamp Δt |
| Animation blend "pops" or spins the long way | Quaternion hemisphere mismatch / blending global poses | Negate quaternion when dot < 0; blend local poses |
| Objects lag a frame behind what they're attached to | Update order | Buckets/phases; update parent before child; post-anim attach pass |
| Stutter when entering new areas | Synchronous loading or allocation | Async streaming, preloading, fixed-size chunk allocators |
| Memory "fills up" over a long session | Fragmentation | Pools/stack allocators, relocation with handles |
| Random crashes after an object dies | Dangling pointers | Generation-checked handles |
| Flickering far geometry | Depth precision | Reversed-Z float depth, tighter near plane |
| Fast projectiles pass through walls | Discrete collision | Ray/shape casts or continuous collision detection |
| Shadow acne / peter-panning | Bias tuning | Slope-scaled bias, normal offset, cascade fitting |
| Mysterious multithreaded bugs only on ARM | Weak memory ordering | Correct acquire/release semantics |
| Long hitches every few seconds | GC in scripting VM / bulk allocation | Incremental GC, pooled objects, budgets |
