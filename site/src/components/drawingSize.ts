/** Reserve the space of the inline drawings emitted by letterImage and the A1
 * picture helper. Other picture formats keep their own intrinsic sizing. */
export function drawingSize(src: string) {
  if (!src.startsWith('data:image/svg+xml,')) return;
  const tag = src.split('%3E', 1)[0];
  const size = /%20width%3D%22(\d+)%22%20height%3D%22(\d+)%22/.exec(tag);
  if (size) return { width: Number(size[1]), height: Number(size[2]), loading: 'lazy' as const };
}
