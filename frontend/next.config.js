/** @type {import('next').NextConfig} */
const nextConfig = {
  // API proxy: Routes /backend/* requests to FastAPI backend
  // This avoids CORS issues during development
  async rewrites() {
    return [
      {
        source: "/backend/:path*",
        destination: "http://localhost:5000/api/v1/:path*",
      },
    ];
  },
};

module.exports = nextConfig;
