// SPDX-License-Identifier: MPL-2.0

package mcpserver

import (
	"context"
	"errors"
	"fmt"
	"os"
	"testing"
	"time"

	"github.com/modelcontextprotocol/go-sdk/mcp"

	"github.com/StephanMeijer/whatsapp-mcp/internal/store"
	"github.com/StephanMeijer/whatsapp-mcp/internal/storetest"
)

func TestDownloadVideosPagesAllResults(t *testing.T) {
	const group = "1234@g.us"
	st := storetest.New(t)
	msgs := []store.Message{
		{ChatJID: alice, MessageID: "direct-video", Timestamp: 10, MediaType: store.MediaVideo},
		{ChatJID: group, MessageID: "before-window", Timestamp: 5, MediaType: store.MediaVideo},
		{ChatJID: group, MessageID: "end-of-window", Timestamp: 20, MediaType: store.MediaVideo},
		{ChatJID: group, MessageID: "deleted", Timestamp: 10, MediaType: store.MediaVideo},
		{ChatJID: group, MessageID: "unavailable", Timestamp: 10, MediaType: store.MediaVideo},
	}
	for i := range 205 {
		msgs = append(msgs, store.Message{ChatJID: group, MessageID: fmt.Sprint(i), Timestamp: 10, MediaType: store.MediaVideo})
	}
	ctx := context.Background()
	if err := st.Save(ctx, nil, msgs); err != nil {
		t.Fatal(err)
	}
	if _, err := st.MarkDeleted(ctx, group, "deleted"); err != nil {
		t.Fatal(err)
	}
	fake := &fakeWA{saveVideo: func(_ context.Context, m store.Message, dir *os.Root) (bool, error) {
		if m.MessageID == "unavailable" {
			return false, errors.New("video expired")
		}
		return false, dir.WriteFile(m.MessageID+".mp4", nil, 0600)
	}}
	cs := connect(t, fake, st, Options{VideoDir: t.TempDir()})
	var started videoDownloadStatus
	args := map[string]any{"chat_jid": group, "since": formatUnix(10), "until": formatUnix(20)}
	if res := call(t, cs, "download_videos", args, &started); res.IsError || started.State != "running" {
		t.Fatalf("start: %+v, %+v", started, res.Content)
	}
	finished := waitForVideoExport(t, cs)
	if finished.State != "completed_with_errors" || finished.Saved != 205 || finished.Failed != 1 {
		t.Fatalf("export: %+v", finished)
	}
	if data, err := os.ReadFile(finished.ErrorsFile); err != nil ||
		string(data) != "{\"error\":\"video expired\",\"message_id\":\"unavailable\"}\n" {
		t.Fatalf("failure report: %q, %v", data, err)
	}
	if res := call(t, cs, "download_videos", map[string]any{"chat_jid": alice, "message_id": "direct-video"}, &started); res.IsError {
		t.Fatalf("single video: %+v", res.Content)
	}
	if direct := waitForVideoExport(t, cs); direct.State != "completed" || direct.Saved != 1 || direct.Directory == finished.Directory {
		t.Fatalf("direct export: %+v", direct)
	}
}

func waitForVideoExport(t *testing.T, cs *mcp.ClientSession) videoDownloadStatus {
	t.Helper()
	var status videoDownloadStatus
	deadline := time.Now().Add(10 * time.Second)
	for time.Now().Before(deadline) {
		if res := call(t, cs, "video_download_status", nil, &status); res.IsError {
			t.Fatalf("status: %+v", res.Content)
		}
		if status.State != "running" && status.State != "cancelling" {
			return status
		}
		time.Sleep(10 * time.Millisecond)
	}
	t.Fatalf("export took too long: %+v", status)
	return status
}
