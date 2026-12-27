// SPDX-License-Identifier: MPL-2.0

package wa

import (
	"context"
	"errors"
	"os"
	"strings"
	"testing"

	"go.mau.fi/whatsmeow"
	"go.mau.fi/whatsmeow/proto/waE2E"
	"google.golang.org/protobuf/proto"

	"github.com/StephanMeijer/whatsapp-mcp/internal/store"
)

func TestSaveVideoAboveInlineLimit(t *testing.T) {
	c, fake, _, _ := newTestClient(t)
	ctx := context.Background()
	dir, err := os.OpenRoot(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	defer dir.Close()
	size := MaxMediaBytes + 1
	fake.download = make([]byte, size)
	video := &waE2E.VideoMessage{Mimetype: proto.String("video/mp4"), FileLength: proto.Uint64(uint64(size))}
	m := store.Message{MediaType: store.MediaVideo, MessageID: "large",
		MediaRef: mediaRef(&waE2E.Message{VideoMessage: video}, false)}
	if exists, err := c.SaveVideo(ctx, m, dir); exists || err != nil {
		t.Fatalf("save video: exists=%v, err=%v", exists, err)
	}
	files, err := os.ReadDir(dir.Name())
	if err != nil || len(files) != 1 || !strings.HasSuffix(files[0].Name(), ".mp4") {
		t.Fatalf("export directory: %v, %v", files, err)
	}
	info, err := files[0].Info()
	if err != nil || info.Size() != int64(size) {
		t.Fatalf("saved file: %v, %v", info, err)
	}
	fake.downloadErr = whatsmeow.ErrMediaDownloadFailedWith404
	if exists, err := c.SaveVideo(ctx, m, dir); !exists || err != nil {
		t.Fatalf("repeat save: exists=%v, err=%v", exists, err)
	}
	m.MessageID = "unavailable"
	if _, err := c.SaveVideo(ctx, m, dir); err == nil || !strings.Contains(err.Error(), "no longer") {
		t.Fatalf("unavailable video: %v", err)
	}
	files, err = os.ReadDir(dir.Name())
	if err != nil || len(files) != 1 {
		t.Fatalf("failed download left another file: %v, %v", files, err)
	}
	video.ViewOnce = proto.Bool(true)
	m.MediaRef = mediaRef(&waE2E.Message{VideoMessage: video}, false)
	if _, err := c.SaveVideo(ctx, m, dir); !errors.Is(err, ErrNotVideo) {
		t.Fatalf("view-once video: %v", err)
	}
}
