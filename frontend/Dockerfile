FROM node:22-slim
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ .
RUN npm run build
USER node
CMD ["node_modules/.bin/next","start","-H","0.0.0.0","-p","3200"]
