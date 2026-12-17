FROM python:3.12-slim
ARG RELEASE=v1.0
ENV RELEASE=${RELEASE}
WORKDIR /app
COPY app/app.py /app/app.py
# The persistence hook ships in every image, then is removed from the known-good build.
# v1.0 therefore has no /app/hooks (IOC-1 absent); v1.1 and v1.2 keep it (IOC-1 present).
COPY hooks/ /app/hooks/
RUN if [ "$RELEASE" = "v1.0" ]; then rm -rf /app/hooks; fi
EXPOSE 8000
CMD ["python", "/app/app.py"]
