# Base image
FROM node:22-slim AS base
RUN npm install -g pnpm@9
ENV PNPM_HOME="/pnpm"
ENV PATH="$PNPM_HOME:$PATH"

# Working directory
WORKDIR /app

# Copy root config files
COPY pnpm-workspace.yaml package.json ./

# Copy apps/web specific config
COPY apps/web/package.json ./apps/web/

# Install dependencies
RUN pnpm install

# Copy all source files
COPY . .

# Build Next.js app
# Build Next.js app
WORKDIR /app/apps/web
ENV CI=true
RUN npm run build

# Final stage
EXPOSE 3000
CMD ["npm", "run", "start"]
