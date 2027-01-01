FROM python@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76

WORKDIR /project
COPY verification-requirements.txt /tmp/verification-requirements.txt
RUN python -m pip install --no-cache-dir --disable-pip-version-check -r /tmp/verification-requirements.txt
ENV PYTHONPATH=/project/src
ENV PYTHONWARNINGS=ignore::DeprecationWarning
