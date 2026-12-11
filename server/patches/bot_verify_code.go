// ExtraGram: delivers login codes to the ExtraGram Telegram bot instead of SMS.
package bot

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"time"

	"github.com/teamgram/proto/mtproto"
	"github.com/teamgram/teamgram-server/pkg/code/conf"

	"github.com/zeromicro/go-zero/core/logx"
)

func New(c *conf.SmsVerifyCodeConfig) *botVerifyCode {
	return &botVerifyCode{
		code:   c,
		client: &http.Client{Timeout: 8 * time.Second},
	}
}

type botVerifyCode struct {
	code   *conf.SmsVerifyCodeConfig
	client *http.Client
}

// SendSmsVerifyCode POSTs {phone, code} to the bot. The returned string is stored as extraData and
// compared against the code the user types in VerifySmsCode.
func (m *botVerifyCode) SendSmsVerifyCode(ctx context.Context, phoneNumber, code, codeHash string) (string, error) {
	payload, err := json.Marshal(map[string]string{"phone": phoneNumber, "code": code})
	if err != nil {
		return "", err
	}

	req, err := http.NewRequestWithContext(context.Background(), http.MethodPost, m.code.SendCodeUrl, bytes.NewReader(payload))
	if err != nil {
		return "", err
	}
	req.Header.Set("Content-Type", "application/json")
	req.Header.Set("X-Secret", m.code.Secret)

	resp, err := m.client.Do(req)
	if err != nil {
		logx.Errorf("code bot request error: %v", err)
		return "", err
	}
	defer resp.Body.Close()
	_, _ = io.Copy(io.Discard, resp.Body)

	switch resp.StatusCode {
	case http.StatusOK:
		return code, nil
	case http.StatusNotFound:
		// number was never issued by the bot
		return "", mtproto.ErrPhoneNumberInvalid
	default:
		logx.Errorf("code bot returned status %d", resp.StatusCode)
		return "", fmt.Errorf("code bot status %d", resp.StatusCode)
	}
}

func (m *botVerifyCode) VerifySmsCode(ctx context.Context, codeHash, code, extraData string) error {
	if code == "" || extraData == "" || code != extraData {
		return mtproto.ErrPhoneCodeInvalid
	}
	return nil
}
