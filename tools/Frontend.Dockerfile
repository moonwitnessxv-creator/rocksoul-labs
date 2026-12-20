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
    else npm install --no-audit --no-fund && npm run build; fi
RUN if [ -f dist/client/index.html ]; then cp -r dist/client /public; else cp -r dist /public; fi

FROM nginx:alpine
COPY --from=source /public/ /usr/share/nginx/html/
COPY tools/surface.conf /etc/nginx/conf.d/default.conf
