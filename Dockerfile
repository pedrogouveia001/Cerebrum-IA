# Stage 1: Build the Rust backend
FROM rust:slim-bookworm AS builder

WORKDIR /app

# Install system dependencies (build-essential, sqlite, and Tauri compile dependencies)
RUN apt-get update && apt-get install -y \
    build-essential \
    libsqlite3-dev \
    pkg-config \
    libgtk-3-dev \
    libwebkit2gtk-4.1-dev \
    libjavascriptcoregtk-4.1-dev \
    libsoup-3.0-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy the Cargo files
COPY src-tauri/Cargo.toml src-tauri/Cargo.lock ./src-tauri/

# Create a dummy src/main.rs and src/lib.rs to build dependencies and cache them
RUN mkdir -p src-tauri/src && \
    echo "fn main() {}" > src-tauri/src/main.rs && \
    echo "" > src-tauri/src/lib.rs && \
    cargo build --release --manifest-path src-tauri/Cargo.toml

# Copy the actual source code
COPY src-tauri/src ./src-tauri/src
COPY src-tauri/build.rs ./src-tauri/
COPY src-tauri/tauri.conf.json ./src-tauri/
COPY src-tauri/capabilities ./src-tauri/capabilities
COPY src-tauri/icons ./src-tauri/icons
COPY dist ./dist

# Rebuild the application
RUN touch src-tauri/src/main.rs && cargo build --release --manifest-path src-tauri/Cargo.toml

# Stage 2: Final minimal runtime image
FROM debian:bookworm-slim

WORKDIR /app

# Install runtime dependencies (sqlite, openssl, ca-certificates, and Tauri runtime libraries)
RUN apt-get update && apt-get install -y \
    ca-certificates \
    libsqlite3-0 \
    libgtk-3-0 \
    libwebkit2gtk-4.1-0 \
    && rm -rf /var/lib/apt/lists/*

# Copy the compiled binary from builder
COPY --from=builder /app/src-tauri/target/release/cerebrum_ia ./cerebrum_ia

# Copy the static frontend files
COPY dist ./Cerebrum_IA/dist

# Expose port (Render sets PORT environment variable, default to 8080)
EXPOSE 8080

# Run the server with --server flag to start only the HTTP server
CMD ["./cerebrum_ia", "--server"]
