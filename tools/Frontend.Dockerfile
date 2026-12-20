FROM node:22-bookworm AS source
WORKDIR /build
RUN corepack enable
COPY packages/rocksoul-ui/ packages/rocksoul-ui/
RUN cd packages/rocksoul-ui && npm install --no-audit --no-fund && npm run build
RUN ln -s rocksoul-ui packages/ui
ARG SURFACE
COPY apps/rocksoul-${SURFACE}/ apps/rocksoul-${SURFACE}/
WORKDIR /build/apps/rocksoul-${SURFACE}
RUN if [ "$SURFACE" = web ]; then \
      pnpm install --frozen-lockfile && pnpm run build; \
    else \
      (cd /build/packages/rocksoul-ui && npm pack --pack-destination /tmp) && \
      archive=$(ls /tmp/rocksoul-ui-*.tgz) && \
      npm pkg set "dependencies.@rocksoul/ui=file:$archive" && \
      npm install --no-audit --no-fund && \
      npm pkg set "dependencies.@rocksoul/ui=github:bjo163/rocksoul-ui#68b1f16192a2bbd4694f5b75efee675a4272aabf" && \
      npm run build; fi
RUN if [ -f dist/client/index.html ]; then cp -r dist/client /public; else cp -r dist /public; fi

FROM nginx:alpine
COPY --from=source /public/ /usr/share/nginx/html/
COPY tools/surface.conf /etc/nginx/conf.d/default.conf
