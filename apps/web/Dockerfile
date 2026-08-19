FROM node:22-slim
WORKDIR /app
COPY package.json ./
RUN corepack enable && pnpm install --frozen-lockfile || pnpm install
COPY . .
RUN pnpm build
ENV PORT=3000
EXPOSE 3000
CMD ["node", "build/index.js"]
