package http3lab

import (
	"context"
	"crypto/ecdsa"
	"crypto/elliptic"
	"crypto/rand"
	"crypto/tls"
	"crypto/x509"
	"crypto/x509/pkix"
	"encoding/pem"
	"errors"
	"fmt"
	"io"
	"math/big"
	"net"
	"net/http"
	"sync"
	"testing"
	"time"

	"github.com/quic-go/quic-go/http3"
)

// Ephemeral self-signed certificate: trust ONLY this certificate, never skip
// verification. It is valid for the owned loopback endpoint, not the Internet.
func certificate(t *testing.T) (tls.Certificate, *x509.CertPool) {
	t.Helper()
	key, err := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
	if err != nil {
		t.Fatal(err)
	}
	serial, err := rand.Int(rand.Reader, new(big.Int).Lsh(big.NewInt(1), 128))
	if err != nil {
		t.Fatal(err)
	}
	template := &x509.Certificate{
		SerialNumber: serial, Subject: pkix.Name{CommonName: "HTTP3 learning fixture"},
		NotBefore: time.Now().Add(-time.Minute), NotAfter: time.Now().Add(time.Hour),
		IPAddresses: []net.IP{net.ParseIP("127.0.0.1")},
		KeyUsage:    x509.KeyUsageDigitalSignature,
		ExtKeyUsage: []x509.ExtKeyUsage{x509.ExtKeyUsageServerAuth},
	}
	der, err := x509.CreateCertificate(rand.Reader, template, template, &key.PublicKey, key)
	if err != nil {
		t.Fatal(err)
	}
	keyDER, err := x509.MarshalPKCS8PrivateKey(key)
	if err != nil {
		t.Fatal(err)
	}
	certPEM := pem.EncodeToMemory(&pem.Block{Type: "CERTIFICATE", Bytes: der})
	cert, err := tls.X509KeyPair(certPEM, pem.EncodeToMemory(&pem.Block{Type: "PRIVATE KEY", Bytes: keyDER}))
	if err != nil {
		t.Fatal(err)
	}
	roots := x509.NewCertPool()
	if !roots.AppendCertsFromPEM(certPEM) {
		t.Fatal("certificate not loaded")
	}
	return cert, roots
}

func TestHTTP3StreamsAndTrust(t *testing.T) {
	cert, roots := certificate(t)
	socket, err := net.ListenPacket("udp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	defer socket.Close()
	slowStarted, releaseSlow := make(chan struct{}), make(chan struct{})
	var once sync.Once
	defer once.Do(func() { close(releaseSlow) })
	server := &http3.Server{
		TLSConfig: &tls.Config{Certificates: []tls.Certificate{cert}, MinVersion: tls.VersionTLS13},
		Handler: http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			if r.URL.Path == "/slow" {
				close(slowStarted)
				select {
				case <-releaseSlow:
				case <-r.Context().Done():
					return
				}
			}
			w.Header().Set("Content-Type", "text/plain")
			fmt.Fprintf(w, "%s %s", r.Proto, r.URL.Path)
		}),
	}
	served := make(chan error, 1)
	go func() { served <- server.Serve(socket) }()
	defer func() { server.Close(); <-served }()
	transport := &http3.Transport{TLSClientConfig: &tls.Config{RootCAs: roots, MinVersion: tls.VersionTLS13}}
	defer transport.Close()
	client := &http.Client{Transport: transport, Timeout: 5 * time.Second}
	origin := "https://" + socket.LocalAddr().String()
	get := func(path string) (string, error) {
		ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
		defer cancel()
		req, err := http.NewRequestWithContext(ctx, http.MethodGet, origin+path, nil)
		if err != nil {
			return "", err
		}
		response, err := client.Do(req)
		if err != nil {
			return "", err
		}
		defer response.Body.Close()
		if response.ProtoMajor != 3 || response.StatusCode != 200 {
			return "", fmt.Errorf("unexpected response %s %d", response.Proto, response.StatusCode)
		}
		body, err := io.ReadAll(io.LimitReader(response.Body, 1024))
		return string(body), err
	}
	slowResult := make(chan error, 1)
	go func() {
		body, err := get("/slow")
		if err == nil && body != "HTTP/3.0 /slow" {
			err = fmt.Errorf("unexpected body %q", body)
		}
		slowResult <- err
	}()
	select {
	case <-slowStarted:
	case <-time.After(5 * time.Second):
		t.Fatal("slow request never started")
	}
	body, err := get("/fast")
	if err != nil || body != "HTTP/3.0 /fast" {
		t.Fatalf("fast stream: %q %v", body, err)
	}
	// Fast response completed while the slow handler is still blocked.
	once.Do(func() { close(releaseSlow) })
	if err := <-slowResult; err != nil {
		t.Fatal(err)
	}
	untrusted := &http3.Transport{TLSClientConfig: &tls.Config{RootCAs: x509.NewCertPool()}}
	defer untrusted.Close()
	badClient := &http.Client{Transport: untrusted, Timeout: 5 * time.Second}
	response, err := badClient.Get(origin + "/fast")
	if err == nil {
		response.Body.Close()
		t.Fatal("untrusted certificate was accepted")
	}
	var untrustedCertificate x509.UnknownAuthorityError
	if !errors.As(err, &untrustedCertificate) {
		t.Fatalf("expected certificate authority failure, got %T: %v", err, err)
	}
	t.Log("HTTP/3 fast response completed before slow release; untrusted certificate rejected")
}
