# ──────────────────────────────────────────────────────────────
# Tiltfile — BonsAI stacks  (no f-strings, explicit dockerfile=)
# ──────────────────────────────────────────────────────────────

# 1️⃣  Toggle optional modules
ENABLED_MODULES = [
    "martech_agent",
    # "finance_agent",
]

# 2️⃣  Ensure the external Docker network exists
local_resource(
    "ensure-bonsai-net",
    cmd="docker network inspect bonsai-net >/dev/null 2>&1 || docker network create bonsai-net",
    allow_parallel=True,
)

# 3️⃣  Collect docker-compose files
compose_files = ["backend/docker-compose.yml"]
for mod in ENABLED_MODULES:
    compose_files.append("modules/" + mod + "/docker-compose.yml")

docker_compose(compose_files)

# 4️⃣  Explicit docker_build() calls only for martech images
if "martech_agent" in ENABLED_MODULES:
    MODULE_PATH = "modules/martech_agent"

    docker_build(
    "martech-api",
    context=MODULE_PATH,
    dockerfile=MODULE_PATH + "/Dockerfile",
    live_update=[sync(MODULE_PATH, "/app")],
    ignore=["data/**"],          # 👈  path is **relative to context**
    )

    # docker_build(
    # "martech-progress-server",
    # context=MODULE_PATH,
    # dockerfile=MODULE_PATH + "/Dockerfile.progress",
    # live_update=[sync(MODULE_PATH, "/app")],
    # ignore=["data/**"],
    # )

    docker_build(
        "martech-plot-server",
        context=MODULE_PATH,
        dockerfile=MODULE_PATH + "/Dockerfile.plot",
        live_update=[sync(MODULE_PATH, "/app")],
        ignore=["data/**"],
    )

    docker_build(
        "martech-summary-server",
        context=MODULE_PATH,
        dockerfile=MODULE_PATH + "/Dockerfile.summary",
        live_update=[sync(MODULE_PATH, "/app")],
        ignore=["data/**"],
    )

# 5️⃣  Resource grouping / dependencies (needed because of external net)
dc_resource(
    "bonsai-backend",
    labels=["core"],
    resource_deps=["ensure-bonsai-net"],
)

if "martech_agent" in ENABLED_MODULES:
    for svc in [
        "martech-api",
        # "martech-progress-server",
        "martech-plot-server",
        "martech-summary-server",
    ]:
        dc_resource(
            svc,
            labels=["martech_agent"],
            resource_deps=["ensure-bonsai-net"],
        )
