/** @type {import('next').NextConfig} */
const nextConfig = {
  // API proxy: Routes /backend/* requests to FastAPI backend
  // This avoids CORS issues during development
  async rewrites() {
    return [
      {
        source: "/backend/:path*",
        // NOTE: Using port 8000 because macOS AirPlay uses port 5000
        destination: "http://localhost:8000/api/v1/:path*",
      },
    ];
  },
};

module.exports = nextConfig;
