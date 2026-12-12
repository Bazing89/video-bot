import { StatusBar } from 'expo-status-bar';
import * as Clipboard from 'expo-clipboard';
import { useState } from 'react';
import {
  ActivityIndicator,
  KeyboardAvoidingView,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';

const API_URL = process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:8001';

type JobResult = { status: string; video_id?: string; message?: string; job_id?: number; error?: string; playback_seconds?: number };
type ActivityLine = { text: string; tone?: 'muted' | 'success' | 'error' };

function isYouTubeUrl(value: string) {
  return /^(https?:\/\/)?(www\.)?(youtube\.com|youtu\.be)\/.+$/i.test(value.trim());
}

export default function App() {
  const [url, setUrl] = useState('');
  const [isRunning, setIsRunning] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<JobResult | null>(null);
  const [activity, setActivity] = useState<ActivityLine[]>([
    { text: '$ video-bot ready — waiting for a YouTube link', tone: 'muted' },
  ]);

  const log = (text: string, tone?: ActivityLine['tone']) => {
    setActivity((current) => [...current, { text, tone }]);
  };

  const pasteUrl = async () => {
    const clipboardUrl = await Clipboard.getStringAsync();
    if (clipboardUrl) {
      setUrl(clipboardUrl.trim());
      setError('');
      setResult(null);
    }
  };

  const runView = async () => {
    const cleanUrl = url.trim();
    setError('');
    setResult(null);
    setActivity([]);
    if (!cleanUrl) {
      setError('Paste a YouTube link to get started.');
      log('$ run blocked — no link provided', 'error');
      return;
    }
    if (!isYouTubeUrl(cleanUrl)) {
      setError('That link does not look like a YouTube URL.');
      log('$ run blocked — invalid YouTube URL', 'error');
      return;
    }

    setIsRunning(true);
    log('$ starting automation');
    log('> validating YouTube URL');
    try {
      log('> sending request to /api/v1/views/generate');
      const response = await fetch(`${API_URL}/api/v1/views/generate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ video_url: cleanUrl, device_type: 'mobile' }),
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail ?? 'The request could not be completed.');
      log(`> API responded ${response.status}`);
      if (!payload.job_id) throw new Error('The API did not return a job ID.');
      log(`> job ${payload.job_id} queued — polling status`);

      for (let attempt = 0; attempt < 90; attempt += 1) {
        await new Promise((resolve) => setTimeout(resolve, 1000));
        const statusResponse = await fetch(`${API_URL}/api/v1/views/generate/${payload.job_id}`);
        const statusPayload = await statusResponse.json();
        if (!statusResponse.ok) throw new Error(statusPayload.detail ?? 'Unable to read job status.');
        log(`> status: ${statusPayload.status}`);
        if (statusPayload.status === 'playback_verified') {
          log('✓ authorized playback verified successfully', 'success');
          setResult(statusPayload);
          break;
        }
        if (statusPayload.status === 'failed') {
          throw new Error(statusPayload.error ?? 'Playback verification failed.');
        }
        if (attempt === 89) throw new Error('The job timed out while waiting for verification.');
      }
    } catch (requestError) {
      const message = requestError instanceof Error ? requestError.message : 'Unable to reach the Video Bot API.';
      setError(message);
      log(`✕ ${message}`, 'error');
    } finally {
      setIsRunning(false);
    }
  };

  return (
    <SafeAreaProvider>
      <SafeAreaView style={styles.safeArea}>
        <StatusBar style="light" />
        <KeyboardAvoidingView style={styles.flex} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
          <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
          <View style={styles.header}>
            <View style={styles.logo}><Text style={styles.logoMark}>▶</Text></View>
            <View><Text style={styles.eyebrow}>VIDEO BOT</Text><Text style={styles.title}>Turn a link into a run.</Text></View>
          </View>
          <Text style={styles.subtitle}>Paste a YouTube link below and let the automation handle the rest.</Text>

          <View style={styles.card}>
            <View style={styles.cardHeading}>
              <Text style={styles.cardTitle}>New view run</Text>
              <View style={styles.readyPill}><View style={styles.readyDot} /><Text style={styles.readyText}>READY</Text></View>
            </View>
            <Text style={styles.label}>YOUTUBE LINK</Text>
            <View style={[styles.inputRow, error ? styles.inputError : null]}>
              <TextInput
                testID="youtube-url-input"
                value={url}
                onChangeText={(value) => { setUrl(value); setError(''); setResult(null); }}
                placeholder="https://youtube.com/watch?v=..."
                placeholderTextColor="#718096"
                autoCapitalize="none"
                autoCorrect={false}
                keyboardType="url"
                style={styles.input}
              />
              <Pressable testID="paste-button" onPress={pasteUrl} style={styles.pasteButton}><Text style={styles.pasteText}>Paste</Text></Pressable>
            </View>
            {!!error && <Text style={styles.errorText}>{error}</Text>}
            <Pressable testID="run-button" onPress={runView} disabled={isRunning} style={({ pressed }) => [styles.runButton, pressed && styles.pressed, isRunning && styles.disabled]}>
              {isRunning ? <ActivityIndicator color="#07111f" /> : <Text style={styles.runButtonText}>Run automation  →</Text>}
            </Pressable>
          </View>

          <View style={styles.terminal} testID="activity-terminal">
            <View style={styles.terminalHeader}>
              <View style={styles.terminalDots}>
                <View style={[styles.terminalDot, { backgroundColor: '#f27b7b' }]} />
                <View style={[styles.terminalDot, { backgroundColor: '#f2c56b' }]} />
                <View style={[styles.terminalDot, { backgroundColor: '#68e0c0' }]} />
              </View>
              <Text style={styles.terminalTitle}>LIVE ACTIVITY</Text>
            </View>
            <View style={styles.terminalBody}>
              {activity.map((line, index) => (
                <Text key={`${line.text}-${index}`} style={[styles.terminalLine, line.tone === 'success' && styles.terminalSuccess, line.tone === 'error' && styles.terminalError]}>
                  {line.text}
                </Text>
              ))}
              {isRunning && <Text style={styles.cursor}>▋</Text>}
            </View>
          </View>

          {isRunning && <View style={styles.statusCard}><ActivityIndicator color="#68e0c0" /><View style={styles.statusCopy}><Text style={styles.statusTitle}>Your run is in progress</Text><Text style={styles.statusBody}>Keeping this screen open until the API confirms completion.</Text></View></View>}
          {result && !isRunning && <View style={styles.successCard} testID="success-message"><View style={styles.successIcon}><Text style={styles.check}>✓</Text></View><View style={styles.statusCopy}><Text style={styles.successTitle}>Playback verified successfully</Text><Text style={styles.statusBody}>{result.video_id ? `Video ${result.video_id} played for ${Math.round(result.playback_seconds ?? 0)} seconds.` : 'Authorized playback was verified.'}</Text></View></View>}

          <View style={styles.infoRow}><Text style={styles.infoIcon}>i</Text><Text style={styles.infoText}>Only use links you have permission to process. Check YouTube’s terms before automating.</Text></View>
          </ScrollView>
        </KeyboardAvoidingView>
      </SafeAreaView>
    </SafeAreaProvider>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: '#07111f' }, flex: { flex: 1 }, content: { flexGrow: 1, padding: 24, paddingTop: 34 },
  header: { flexDirection: 'row', alignItems: 'center', gap: 14, marginBottom: 24 }, logo: { width: 46, height: 46, borderRadius: 14, backgroundColor: '#68e0c0', alignItems: 'center', justifyContent: 'center' }, logoMark: { color: '#07111f', fontSize: 21, fontWeight: '900', marginLeft: 2 }, eyebrow: { color: '#68e0c0', fontSize: 12, fontWeight: '800', letterSpacing: 2 }, title: { color: '#f5f7fa', fontSize: 25, fontWeight: '800', marginTop: 4 }, subtitle: { color: '#aab7c8', fontSize: 16, lineHeight: 24, marginBottom: 28, maxWidth: 340 },
  card: { backgroundColor: '#101d2d', borderColor: '#1d3147', borderWidth: 1, borderRadius: 22, padding: 20 }, cardHeading: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 26 }, cardTitle: { color: '#f5f7fa', fontSize: 19, fontWeight: '700' }, readyPill: { flexDirection: 'row', alignItems: 'center', backgroundColor: '#153c3a', borderRadius: 20, paddingHorizontal: 10, paddingVertical: 6 }, readyDot: { width: 6, height: 6, borderRadius: 3, backgroundColor: '#68e0c0', marginRight: 6 }, readyText: { color: '#68e0c0', fontSize: 10, fontWeight: '800', letterSpacing: 1 }, label: { color: '#718096', fontSize: 11, fontWeight: '800', letterSpacing: 1.3, marginBottom: 9 },
  inputRow: { flexDirection: 'row', alignItems: 'center', borderWidth: 1, borderColor: '#2a4058', borderRadius: 13, backgroundColor: '#0b1726', paddingLeft: 14 }, inputError: { borderColor: '#f27b7b' }, input: { flex: 1, color: '#f5f7fa', fontSize: 14, height: 52 }, pasteButton: { paddingHorizontal: 14, paddingVertical: 10 }, pasteText: { color: '#68e0c0', fontWeight: '700', fontSize: 14 }, errorText: { color: '#f58b8b', marginTop: 9, fontSize: 13 }, runButton: { height: 54, marginTop: 18, borderRadius: 13, backgroundColor: '#68e0c0', alignItems: 'center', justifyContent: 'center' }, runButtonText: { color: '#07111f', fontSize: 16, fontWeight: '800' }, pressed: { opacity: 0.82 }, disabled: { opacity: 0.7 },
  statusCard: { flexDirection: 'row', alignItems: 'center', gap: 15, backgroundColor: '#132c3a', borderColor: '#245165', borderWidth: 1, borderRadius: 18, padding: 18, marginTop: 18 }, successCard: { flexDirection: 'row', alignItems: 'center', gap: 15, backgroundColor: '#12372f', borderColor: '#2d826f', borderWidth: 1, borderRadius: 18, padding: 18, marginTop: 18 }, successIcon: { width: 36, height: 36, borderRadius: 18, backgroundColor: '#68e0c0', alignItems: 'center', justifyContent: 'center' }, check: { color: '#07111f', fontSize: 22, fontWeight: '900' }, statusCopy: { flex: 1 }, statusTitle: { color: '#b5f5e6', fontSize: 15, fontWeight: '800', marginBottom: 3 }, successTitle: { color: '#b5f5e6', fontSize: 15, fontWeight: '800', marginBottom: 3 }, statusBody: { color: '#aab7c8', fontSize: 13, lineHeight: 19 }, infoRow: { flexDirection: 'row', gap: 9, marginTop: 'auto', paddingTop: 38 }, infoIcon: { color: '#68e0c0', borderColor: '#68e0c0', borderWidth: 1, width: 18, height: 18, borderRadius: 9, textAlign: 'center', lineHeight: 17, fontSize: 12, fontWeight: '800' }, infoText: { flex: 1, color: '#718096', fontSize: 12, lineHeight: 18 },
  terminal: { marginTop: 16, borderRadius: 16, overflow: 'hidden', borderWidth: 1, borderColor: '#263b52', backgroundColor: '#08121e' }, terminalHeader: { height: 34, flexDirection: 'row', alignItems: 'center', paddingHorizontal: 13, backgroundColor: '#122235', borderBottomWidth: 1, borderBottomColor: '#263b52' }, terminalDots: { flexDirection: 'row', gap: 5, marginRight: 10 }, terminalDot: { width: 7, height: 7, borderRadius: 4 }, terminalTitle: { color: '#718096', fontSize: 10, fontWeight: '800', letterSpacing: 1.4 }, terminalBody: { minHeight: 118, padding: 14 }, terminalLine: { color: '#9cb0c5', fontFamily: Platform.OS === 'ios' ? 'Menlo' : 'monospace', fontSize: 11, lineHeight: 20 }, terminalSuccess: { color: '#68e0c0' }, terminalError: { color: '#f27b7b' }, cursor: { color: '#68e0c0', fontFamily: Platform.OS === 'ios' ? 'Menlo' : 'monospace', fontSize: 12, marginTop: 1 },
});
