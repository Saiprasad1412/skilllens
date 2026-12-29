export default {
  devIndicators: false,
  poweredByHeader: false,
  ...(process.env.NEXT_PUBLIC_HOSTED === "1" ? { output: "export" } : {}),
};
