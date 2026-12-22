# ---------- TaskFlow FRONTEND image (multi-stage build) ----------

# Stage 1: "build" - use Node.js to lint and build the static site into /app/dist
FROM node:22-alpine AS build
WORKDIR /app
ARG APP_VERSION=docker
ENV APP_VERSION=${APP_VERSION}
COPY package.json build.js ./
COPY public ./public
RUN npm run build

# Stage 2: "runtime" - only Nginx + the built files (no Node.js in the final image)
FROM nginx:1.27-alpine
# Where Nginx forwards /api requests (override with -e BACKEND_URL=... if needed)
ENV BACKEND_URL=http://backend:5000
COPY nginx/default.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=10s --timeout=3s --retries=5 \
  CMD wget -qO- http://127.0.0.1/nginx-health || exit 1
