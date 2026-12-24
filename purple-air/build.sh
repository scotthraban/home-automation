#!/bin/bash

podman login dhi.io

APPLICATION=purple-air
VERSION=2.0
PLATFORMS=linux/amd64
REGISTRY=docker-registry.hraban.com

podman manifest rm ${APPLICATION}:latest
podman rmi ${APPLICATION}:latest
podman build --platform ${PLATFORMS} --manifest ${APPLICATION}:latest .
podman manifest push ${APPLICATION}:latest ${REGISTRY}/${APPLICATION}:latest

podman manifest rm ${APPLICATION}:${VERSION}
podman rmi ${APPLICATION}:${VERSION}
podman build --platform ${PLATFORMS} --manifest ${APPLICATION}:${VERSION} .
podman manifest push ${APPLICATION}:${VERSION} ${REGISTRY}/${APPLICATION}:${VERSION}
