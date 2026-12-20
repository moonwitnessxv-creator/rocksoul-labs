FROM node:22-bookworm AS source
WORKDIR /build
RUN corepack enable
COPY packages/rocksoul-ui/ packages/rocksoul-ui/

RUN ln -s rocksoul-ui packages/ui
ARG SURFACE
COPY apps/rocksoul-${SURFACE}/ apps/rocksoul-${SURFACE}/
WORKDIR /build/apps/rocksoul-${SURFACE}
RUN if [ "$SURFACE" = web ]; then \
      (cd /build/packages/rocksoul-ui && npm install --no-audit --no-fund && npm run build) && \
      pnpm install --frozen-lockfile && pnpm run build; \
    else \
      pin=$(node -p "require('./package.json').dependencies['@rocksoul/ui'].split('#')[1]") && \
      echo "$pin" | grep -Eq '^[0-9a-f]{40}$' && \
      git init /tmp/ui && git -C /tmp/ui fetch --depth=1 https://github.com/bjo163/rocksoul-ui.git "$pin" && \
      git -C /tmp/ui checkout --detach "$pin" && \
      (cd /tmp/ui && npx --yes npm@11.6.0 install --package-lock=false --legacy-peer-deps --no-audit --no-fund && npm run build && npm pack --pack-destination /tmp) && \
      archive=$(ls /tmp/rocksoul-ui-*.tgz) && \
      npm pkg set "dependencies.@rocksoul/ui=file:$archive" && \
      npm install --no-audit --no-fund && \
      npm pkg set "dependencies.@rocksoul/ui=github:bjo163/rocksoul-ui#$pin" && \
      npm run build; fi
RUN if [ -f dist/client/index.html ]; then cp -r dist/client /public; else cp -r dist /public; fi

FROM nginx:alpine
COPY --from=source /public/ /usr/share/nginx/html/
COPY tools/surface.conf /etc/nginx/conf.d/default.conf
