FROM condaforge/miniforge3:24.11.3-2

ENV DEBIAN_FRONTEND=noninteractive
WORKDIR /app

# g++/make: compile LinearDesign (in the image when LINEARDESIGN=1, or a mounted checkout)
RUN apt-get update && apt-get install -y --no-install-recommends g++ make \
    && rm -rf /var/lib/apt/lists/*

# MCP server env (/app/env). The job manager runs bare "python" (resolved via PATH).
RUN mamba create -y -p /app/env python=3.10 pip && mamba clean -afy
RUN /app/env/bin/pip install --no-cache-dir \
      fastmcp==2.14.1 "mcp<2" loguru==0.7.3 numpy==2.2.6 pandas==2.3.3

# Scripts run `python2 lineardesign` (the upstream Python 2 wrapper) inside repo/LinearDesign
RUN mamba create -y -p /opt/py2 -c conda-forge python=2.7 && mamba clean -afy \
    && ln -s /opt/py2/bin/python2.7 /usr/local/bin/python2

# LinearDesign license: free for academic/non-profit use; redistribution is NOT permitted
# without written permission. It is therefore NOT included by default (the published image
# must not contain it). Build locally with --build-arg LINEARDESIGN=1 to clone and compile it,
# or mount a compiled checkout at /app/repo/LinearDesign.
ARG LINEARDESIGN=0
ARG LD_COMMIT=f0126ca89a8b853088b4bccfd2cc8c378d3678be
RUN mkdir -p /app/repo && if [ "$LINEARDESIGN" = "1" ]; then \
      for i in 1 2 3; do git clone https://github.com/LinearDesignSoftware/LinearDesign /app/repo/LinearDesign && break; sleep 5; done \
      && git -C /app/repo/LinearDesign checkout ${LD_COMMIT} \
      && rm -rf /app/repo/LinearDesign/.git \
      && make -C /app/repo/LinearDesign \
      && test -x /app/repo/LinearDesign/bin/LinearDesign_2D \
      && chmod -R a+rX /app/repo/LinearDesign; \
    fi

COPY --chmod=a+rX src/ ./src/
COPY --chmod=a+rX scripts/ ./scripts/
COPY --chmod=a+rX configs/ ./configs/
COPY --chmod=a+rX examples/ ./examples/

RUN mkdir -p /app/jobs /app/results /app/tmp \
    && chmod a+rwx /app/jobs /app/results /app/tmp

ENV HOME=/tmp \
    PYTHONUNBUFFERED=1 \
    PATH=/app/env/bin:$PATH
ENTRYPOINT []
CMD ["/app/env/bin/python", "src/server.py"]
