export const PICTURE_TYPES = 'image/png,image/jpeg,image/webp'

export async function squarePicture(file: File, size = 256): Promise<string> {
  if (!PICTURE_TYPES.split(',').includes(file.type)) throw new Error('Choose a PNG, JPEG or WebP picture.')
  const picture = await createImageBitmap(file).catch(() => { throw new Error('This picture could not be read.') })
  const side = Math.min(picture.width, picture.height)
  const canvas = Object.assign(document.createElement('canvas'), { width: size, height: size })
  canvas.getContext('2d')!.drawImage(picture, (picture.width - side) / 2, (picture.height - side) / 2, side, side, 0, 0, size, size)
  picture.close()
  return canvas.toDataURL('image/webp', .85)
}
