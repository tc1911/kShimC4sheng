#pragma once

#include <stddef.h>

#include <lvgl.h>

/* Decode a baseline JPEG wallpaper into Buffer and publish it as an ARGB8888
 * image descriptor. Returns 0 on success; negative on malformed JPEG or when
 * the decoded image does not fit Capacity. The caller owns both buffer and
 * descriptor lifetime. */
int kshim_atlas_wallpaper_decode(const void *Data, size_t Size, void *Buffer,
                                 size_t Capacity, lv_image_dsc_t *OutImage);
