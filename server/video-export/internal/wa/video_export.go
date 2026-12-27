// SPDX-License-Identifier: MPL-2.0

package wa

import (
	"context"
	"crypto/rand"
	"crypto/sha256"
	"errors"
	"fmt"
	"mime"
	"os"
	"strings"
	"time"

	"go.mau.fi/whatsmeow/proto/waE2E"

	"github.com/StephanMeijer/whatsapp-mcp/internal/store"
)

// ErrNotVideo marks attachments ineligible for video export.
var ErrNotVideo = errors.New("attachment is not an exportable video")

// SaveVideo passes the destination file directly to whatsmeow. The temporary
// file is published only after the download and its integrity checks succeed.
func (c *Client) SaveVideo(ctx context.Context, m store.Message, dir *os.Root) (bool, error) {
	if m.MediaType != store.MediaVideo && m.MediaType != store.MediaDocument {
		return false, ErrNotVideo
	}
	if len(m.MediaRef) == 0 {
		if m.MediaType == store.MediaDocument {
			return false, ErrNotVideo
		}
		return false, ErrNoMediaRef
	}
	sub, _, err := decodeMediaRef(m.MediaType, m.MediaRef)
	if err != nil {
		return false, err
	}
	mediaType, _, _ := mime.ParseMediaType(sub.GetMimetype())
	if video, ok := sub.(*waE2E.VideoMessage); ok && video.GetViewOnce() {
		return false, ErrNotVideo
	}
	if m.MediaType == store.MediaDocument && !strings.HasPrefix(mediaType, "video/") {
		return false, ErrNotVideo
	}
	if m.ExpiresAt != 0 && m.ExpiresAt <= time.Now().Unix() {
		return false, errors.New("this disappearing message has expired")
	}

	name := fmt.Sprintf("%s-%x%s", time.Unix(m.Timestamp, 0).UTC().Format("20060102-150405"),
		sha256.Sum256([]byte(m.MessageID)), videoExtension(mediaType))
	if info, err := dir.Lstat(name); err == nil {
		if !info.Mode().IsRegular() {
			return false, fmt.Errorf("video destination %q already exists and is not a regular file", name)
		}
		return true, nil
	} else if !errors.Is(err, os.ErrNotExist) {
		return false, err
	}

	tempName := ".video-" + rand.Text() + ".part"
	f, err := dir.OpenFile(tempName, os.O_RDWR|os.O_CREATE|os.O_EXCL, 0600)
	if err != nil {
		return false, err
	}
	defer dir.Remove(tempName)
	err = c.cli.DownloadToFile(ctx, sub, f)
	closeErr := f.Close()
	if mediaGone(err) {
		return false, errors.New("this media is no longer on WhatsApp's servers")
	}
	if err != nil {
		return false, fmt.Errorf("download video: %w", err)
	}
	if closeErr != nil {
		return false, closeErr
	}
	if err := ctx.Err(); err != nil {
		return false, err
	}
	return false, dir.Rename(tempName, name)
}

func videoExtension(mediaType string) string {
	switch mediaType {
	case "", "video/mp4":
		return ".mp4"
	case "video/quicktime":
		return ".mov"
	case "video/webm":
		return ".webm"
	case "video/x-matroska":
		return ".mkv"
	case "video/x-msvideo":
		return ".avi"
	case "video/3gpp":
		return ".3gp"
	case "video/3gpp2":
		return ".3g2"
	case "video/mpeg":
		return ".mpeg"
	default:
		return ".video"
	}
}
