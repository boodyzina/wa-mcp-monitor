// SPDX-License-Identifier: MPL-2.0

package mcpserver

import (
	"context"
	"crypto/sha256"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"sync"
	"time"

	"github.com/modelcontextprotocol/go-sdk/mcp"
	"go.mau.fi/whatsmeow/types"

	"github.com/StephanMeijer/whatsapp-mcp/internal/store"
	"github.com/StephanMeijer/whatsapp-mcp/internal/wa"
)

type downloadVideosIn struct {
	ChatJID   string `json:"chat_jid" jsonschema:"the direct chat or group's JID from list_chats"`
	MessageID string `json:"message_id,omitempty" jsonschema:"download only this message; omit to export the chat's videos"`
	Since     string `json:"since,omitempty" jsonschema:"RFC 3339 inclusive start for a chat export"`
	Until     string `json:"until,omitempty" jsonschema:"RFC 3339 exclusive end for a chat export"`
}

type videoDownloadStatusIn struct {
	Cancel bool `json:"cancel,omitempty" jsonschema:"stop the current export and keep completed downloads"`
}

type videoDownloadStatus struct {
	State      string `json:"state"`
	ChatJID    string `json:"chat_jid,omitempty"`
	Directory  string `json:"directory,omitempty" jsonschema:"absolute local path on the WhatsApp server computer"`
	Saved      int    `json:"saved"`
	Existing   int    `json:"already_saved"`
	Failed     int    `json:"failed"`
	ErrorsFile string `json:"errors_file,omitempty"`
	LastError  string `json:"last_error,omitempty"`
}

// One export at a time keeps disk and bandwidth use bounded while letting
// a single job work through the entire selection.
type videoExports struct {
	tools   *tools
	base    string
	runCtx  context.Context
	mu      sync.Mutex
	current videoDownloadStatus
	cancel  context.CancelFunc
}

func registerVideoTools(s *mcp.Server, t *tools, base string, ctx context.Context) {
	if ctx == nil {
		ctx = context.Background()
	}
	v := &videoExports{tools: t, base: base, runCtx: ctx, current: videoDownloadStatus{State: "idle"}}
	mcp.AddTool(s, &mcp.Tool{
		Name: "download_videos",
		Description: "Save videos from one direct WhatsApp chat or group to the server's local disk. " +
			"Specify a message ID for one video, or export all available archived videos, optionally in a date range. " +
			"Includes video attachments sent as documents. Start the background export, then call video_download_status " +
			"for counts and the folder. Rerunning an export skips previously saved files.",
		Annotations: &mcp.ToolAnnotations{DestructiveHint: new(false), OpenWorldHint: new(true)},
	}, v.start)
	mcp.AddTool(s, &mcp.Tool{
		Name: "video_download_status",
		Description: "Show the current or most recent video export's state, local folder and counts. " +
			"Set cancel to stop an active export and keep completed files.",
		Annotations: &mcp.ToolAnnotations{DestructiveHint: new(false), IdempotentHint: true},
	}, v.status)
}

func (v *videoExports) start(ctx context.Context, _ *mcp.CallToolRequest, in downloadVideosIn) (*mcp.CallToolResult, videoDownloadStatus, error) {
	chat := v.tools.canonicalChat(ctx, in.ChatJID)
	jid, err := types.ParseJID(chat)
	if err != nil || jid.User == "" ||
		(jid.Server != types.GroupServer && jid.Server != types.DefaultUserServer && jid.Server != types.HiddenUserServer) {
		return nil, videoDownloadStatus{}, errors.New("chat_jid must be a direct chat or group JID from list_chats")
	}
	if in.MessageID != "" && (in.Since != "" || in.Until != "") {
		return nil, videoDownloadStatus{}, errors.New("use message_id or a date range")
	}
	since, err := videoDate(in.Since)
	if err != nil {
		return nil, videoDownloadStatus{}, fmt.Errorf("since: %w", err)
	}
	until, err := videoDate(in.Until)
	if err != nil {
		return nil, videoDownloadStatus{}, fmt.Errorf("until: %w", err)
	}
	if since != nil && until != nil && *since >= *until {
		return nil, videoDownloadStatus{}, errors.New("since must be earlier than until")
	}
	var single store.Message
	var through int64
	if in.MessageID != "" {
		single, err = v.tools.store.MessageByID(ctx, chat, in.MessageID)
		if err == nil && single.MediaType != store.MediaVideo && single.MediaType != store.MediaDocument {
			err = wa.ErrNotVideo
		}
	} else {
		through, err = v.tools.store.LastMessageSequence(ctx, chat)
		if err == nil && through == 0 {
			err = errors.New("no messages are archived for this chat")
		}
	}
	if err != nil {
		return nil, videoDownloadStatus{}, err
	}
	if err := ctx.Err(); err != nil {
		return nil, videoDownloadStatus{}, err
	}
	v.mu.Lock()
	defer v.mu.Unlock()
	if v.cancel != nil {
		return nil, videoDownloadStatus{}, errors.New("a video export is active; check video_download_status")
	}
	path, err := filepath.Abs(filepath.Join(v.base, fmt.Sprintf("%x", sha256.Sum256([]byte(chat)))))
	if err != nil {
		return nil, videoDownloadStatus{}, err
	}
	if err := os.MkdirAll(path, 0700); err != nil {
		return nil, videoDownloadStatus{}, err
	}
	dir, err := os.OpenRoot(path)
	if err != nil {
		return nil, videoDownloadStatus{}, err
	}
	jobCtx, cancel := context.WithCancel(v.runCtx)
	v.cancel = cancel
	v.current = videoDownloadStatus{State: "running", ChatJID: chat, Directory: path}
	go v.export(jobCtx, dir, chat, single, through, since, until)
	return nil, v.current, nil
}

func videoDate(s string) (*int64, error) {
	if s == "" {
		return nil, nil
	}
	t, err := time.Parse(time.RFC3339, s)
	if err != nil {
		return nil, errors.New("use an RFC 3339 timestamp")
	}
	seconds := t.Unix()
	if t.Nanosecond() != 0 {
		seconds++
	}
	return &seconds, nil
}

func (v *videoExports) status(_ context.Context, _ *mcp.CallToolRequest, in videoDownloadStatusIn) (*mcp.CallToolResult, videoDownloadStatus, error) {
	v.mu.Lock()
	defer v.mu.Unlock()
	if in.Cancel && v.cancel != nil {
		v.cancel()
		v.current.State = "cancelling"
	}
	return nil, v.current, nil
}

func (v *videoExports) export(ctx context.Context, dir *os.Root, chat string, single store.Message, through int64, since, until *int64) {
	err := v.exportFiles(ctx, dir, chat, single, through, since, until)
	dir.Close()
	v.mu.Lock()
	defer v.mu.Unlock()
	switch {
	case ctx.Err() != nil:
		v.current.State = "cancelled"
	case err != nil:
		v.current.State = "failed"
		v.current.LastError = err.Error()
	case v.current.Failed > 0:
		v.current.State = "completed_with_errors"
	default:
		v.current.State = "completed"
	}
	v.cancel()
	v.cancel = nil
}

func (v *videoExports) exportFiles(ctx context.Context, dir *os.Root, chat string, single store.Message, through int64, since, until *int64) error {
	var report *os.File
	save := func(message store.Message) error {
		if err := ctx.Err(); err != nil {
			return err
		}
		exists, err := v.tools.wa.SaveVideo(ctx, message, dir)
		if err != nil && ctx.Err() != nil {
			return ctx.Err()
		}
		if errors.Is(err, wa.ErrNotVideo) && single.MessageID == "" {
			return nil
		}
		v.mu.Lock()
		defer v.mu.Unlock()
		switch {
		case err == nil && exists:
			v.current.Existing++
		case err == nil:
			v.current.Saved++
		default:
			v.current.Failed++
			v.current.LastError = err.Error()
			if report == nil {
				name := time.Now().UTC().Format("errors-20060102-150405.000000000") + ".jsonl"
				report, err = dir.OpenFile(name, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
				if err != nil {
					return fmt.Errorf("create video failure report: %w", err)
				}
				v.current.ErrorsFile = filepath.Join(v.current.Directory, name)
			}
			if err := json.NewEncoder(report).Encode(map[string]string{
				"message_id": message.MessageID, "error": v.current.LastError,
			}); err != nil {
				return fmt.Errorf("write video failure report: %w", err)
			}
		}
		return nil
	}
	defer func() {
		if report != nil {
			report.Close()
		}
	}()

	if single.MessageID != "" {
		return save(single)
	}
	var after int64
	for after < through {
		page, err := v.tools.store.VideoCandidates(ctx, chat, after, through, since, until)
		if err != nil || len(page) == 0 {
			return err
		}
		for _, message := range page {
			if err := save(message); err != nil {
				return err
			}
		}
		after = page[len(page)-1].Seq
	}
	return nil
}
