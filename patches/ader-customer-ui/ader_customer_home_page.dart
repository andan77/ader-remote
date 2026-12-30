// ============================================================================
// 에이더 원격 (Ader Remote) · 고객용 초심플 PC 화면  v0.1.0
// ----------------------------------------------------------------------------
// 이 파일은 patches/apply-simple-ui.py 가 patches/ader-customer-ui/ 템플릿에서
// 생성해 flutter/lib/desktop/pages/ader_customer_home_page.dart 로 복사한다.
// 직접 고치지 말고 템플릿(patches/ader-customer-ui/ader_customer_home_page.dart)과
// patches/ader-simple-ui.config.json 을 고친 뒤 다시 적용할 것.
//
// 고객이 보는 것 (2026-12-30 하사원님 확정):
//   [홈]  1) 상단 얇은 막대(창 끌기 / 최소화 / 닫기)
//         2) 에이더 원격 로고·제목
//         3) 내 ID (크게) + [복사]
//         4) 일회용 비밀번호 (크게) + [새로고침]
//         5) 연결 상태 배지 (준비됨 · 서버 연결됨 / 연결 중... / 서버에 연결할 수 없음)
//         6) 도움말 1줄 + 작은 [설정] · 법적 고지(AGPL-3.0) 1줄
//   [설정] 일반 = 오디오 입력 장치만 / 보안 = 비밀번호 + 2FA만 / 정보 = 에이더 원격 버전 + AGPL-3.0
//          (네트워크 · 디스플레이 · 계정 · 프린터 탭은 숨김 — desktop_setting_page.dart 게이트)
//
// 숨김 상담원 모드(선택):
//   kAderAgentToggleEnabled 가 true 이면 Ctrl+Shift+Alt+A 또는 로고 7연타로
//   같은 실행 중에 전체 기능(순정 RustDesk) 화면으로 넘어간다. 재시작하면 다시 고객 화면.
// ============================================================================

import 'dart:async';
import 'dart:convert';
import 'dart:ui' show FontFeature;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_hbb/common.dart';
import 'package:flutter_hbb/consts.dart';
import 'package:flutter_hbb/desktop/pages/desktop_setting_page.dart';
import 'package:flutter_hbb/models/platform_model.dart';
import 'package:flutter_hbb/models/server_model.dart';
import 'package:get/get.dart';
import 'package:url_launcher/url_launcher_string.dart';
import 'package:window_manager/window_manager.dart';

// ---- 생성 값 (apply-simple-ui.py 가 채움) ---------------------------------
const bool kAderCustomerUi = __ADER_CUSTOMER_UI__;
const bool kAderAgentToggleEnabled = __ADER_AGENT_TOGGLE__;
const String kAderBrandName = '__ADER_APP_NAME__';
const String kAderTagline = '__ADER_TAGLINE__';
const String kAderIdLabel = '__ADER_ID_LABEL__';
const String kAderCopyLabel = '__ADER_COPY_LABEL__';
const String kAderCopiedLabel = '__ADER_COPIED_LABEL__';
const String kAderPwLabel = '__ADER_PW_LABEL__';
const String kAderRefreshLabel = '__ADER_REFRESH_LABEL__';
const String kAderRefreshingLabel = '__ADER_REFRESHING_LABEL__';
const String kAderHelpLine = '__ADER_HELP_LINE__';
const String kAderLegalText = '__ADER_LEGAL_TEXT__';
const String kAderLegalUrl = '__ADER_LEGAL_URL__';
const String kAderToastCopied = '__ADER_TOAST_COPIED__';
const String kAderSettingsLabel = '__ADER_SETTINGS_LABEL__';
const String kAderBackLabel = '__ADER_BACK_LABEL__';
const String kAderVersionLabel = '__ADER_VERSION_LABEL__';

const double kAderWindowWidth = __ADER_WINDOW_WIDTH__;
const double kAderWindowHeight = __ADER_WINDOW_HEIGHT__;
const double kAderAgentWindowWidth = __ADER_AGENT_WINDOW_WIDTH__;
const double kAderAgentWindowHeight = __ADER_AGENT_WINDOW_HEIGHT__;

// ---- 팔레트 (화이트 · 블루) ------------------------------------------------
class AderUiColors {
  AderUiColors._();
  static const Color primary = Color(0xFF2563EB);
  static const Color primaryDark = Color(0xFF1D4ED8);
  static const Color primarySoft = Color(0xFFEFF6FF);
  static const Color ink = Color(0xFF0F172A);
  static const Color sub = Color(0xFF64748B);
  static const Color line = Color(0xFFE2E8F0);
  static const Color bg = Color(0xFFF8FAFC);
  static const Color ok = Color(0xFF16A34A);
  static const Color warn = Color(0xFFD97706);
  static const Color bad = Color(0xFFDC2626);
}

// ---- 상담원 모드 전환 게이트 ------------------------------------------------
// DesktopTabPage.build 가 kAderCustomerUi 이면 이 위젯을 반환한다.
// 고객 화면(홈·설정)과 상담원 전체 화면을 한 실행 안에서 오가고,
// 고객 화면일 때 창 크기 고정 · 창 닫기(트레이 숨김)도 여기서 담당한다.
class AderCustomerGate extends StatefulWidget {
  const AderCustomerGate({Key? key, required this.agentBuilder}) : super(key: key);
  final WidgetBuilder agentBuilder;

  @override
  State<AderCustomerGate> createState() => _AderCustomerGateState();
}

class _AderCustomerGateState extends State<AderCustomerGate> with WindowListener {
  bool _agentMode = false;
  bool _showSettings = false;
  int _logoTaps = 0;
  DateTime? _lastLogoTap;

  @override
  void initState() {
    super.initState();
    if (isDesktop) {
      windowManager.addListener(this);
      WidgetsBinding.instance.addPostFrameCallback((_) async {
        await _fitWindow(kAderWindowWidth, kAderWindowHeight, false);
        // main.dart 의 restoreWindowPosition 이 뒤에 실행될 수 있어 한 번 더 맞춘다.
        await Future.delayed(const Duration(milliseconds: 500));
        if (mounted && !_agentMode) {
          await _fitWindow(kAderWindowWidth, kAderWindowHeight, false);
        }
      });
    }
    // 순정 DesktopHomePage 가 넣어 주던 'stop-service' RxBool 을 고객 모드에서도 준비.
    if (!Get.isRegistered<RxBool>(tag: 'stop-service')) {
      Get.put<RxBool>(false.obs, tag: 'stop-service');
    }
    if (kAderAgentToggleEnabled) {
      HardwareKeyboard.instance.addHandler(_onHardwareKey);
    }
  }

  @override
  void dispose() {
    if (kAderAgentToggleEnabled) {
      HardwareKeyboard.instance.removeHandler(_onHardwareKey);
    }
    if (isDesktop) {
      windowManager.removeListener(this);
    }
    super.dispose();
  }

  @override
  void onWindowClose() async {
    if (_agentMode) return;
    // 고객 화면에서 창 닫기 = 트레이로 숨김 (원격지원 서비스는 계속 실행).
    if (isDesktop) {
      await windowManager.hide();
    }
  }

  Future<void> _fitWindow(double width, double height, bool resizable) async {
    if (!isDesktop) return;
    try {
      setResizable(resizable);
      await windowManager.setSize(Size(width, height));
      await windowManager.center();
    } catch (e) {
      debugPrint('ader customer window fit failed: $e');
    }
  }

  bool _onHardwareKey(KeyEvent event) {
    if (event is KeyDownEvent &&
        HardwareKeyboard.instance.isControlPressed &&
        HardwareKeyboard.instance.isShiftPressed &&
        HardwareKeyboard.instance.isAltPressed &&
        event.logicalKey == LogicalKeyboardKey.keyA) {
      _enterAgentMode();
    }
    return false;
  }

  void _onSecretLogoTap() {
    if (!kAderAgentToggleEnabled) return;
    final now = DateTime.now();
    if (_lastLogoTap == null ||
        now.difference(_lastLogoTap!) > const Duration(seconds: 4)) {
      _logoTaps = 1;
    } else {
      _logoTaps++;
    }
    _lastLogoTap = now;
    if (_logoTaps >= 7) {
      _logoTaps = 0;
      _enterAgentMode();
    }
  }

  void _enterAgentMode() {
    if (_agentMode) return;
    setState(() => _agentMode = true);
    _fitWindow(kAderAgentWindowWidth, kAderAgentWindowHeight, true);
  }

  @override
  Widget build(BuildContext context) {
    if (_agentMode) return widget.agentBuilder(context);
    final Widget child = _showSettings
        ? AderCustomerSettingsShell(
            onBack: () => setState(() => _showSettings = false),
          )
        : AderCustomerHomePage(
            onOpenSettings: () => setState(() => _showSettings = true),
            onSecretLogoTap: kAderAgentToggleEnabled ? _onSecretLogoTap : null,
          );
    // 고객 화면은 시스템 다크 모드와 무관하게 화이트·블루 톤 고정.
    return Theme(data: MyTheme.lightTheme, child: child);
  }
}

// ---- 고객용 초심플 홈 --------------------------------------------------------
class AderCustomerHomePage extends StatefulWidget {
  const AderCustomerHomePage({
    Key? key,
    required this.onOpenSettings,
    this.onSecretLogoTap,
  }) : super(key: key);
  final VoidCallback onOpenSettings;
  final VoidCallback? onSecretLogoTap;

  @override
  State<AderCustomerHomePage> createState() => _AderCustomerHomePageState();
}

class _AderCustomerHomePageState extends State<AderCustomerHomePage> {
  Timer? _tickTimer;
  Timer? _copiedTimer;
  Timer? _refreshTimer;
  bool _svcStopped = false;
  int _statusNum = 0;
  bool _copied = false;
  bool _refreshing = false;

  @override
  void initState() {
    super.initState();
    _tick();
    _tickTimer = Timer.periodic(const Duration(seconds: 1), (_) => _tick());
  }

  @override
  void dispose() {
    _tickTimer?.cancel();
    _copiedTimer?.cancel();
    _refreshTimer?.cancel();
    super.dispose();
  }

  Future<void> _tick() async {
    try {
      await gFFI.serverModel.fetchID();
      final raw = await bind.mainGetConnectStatus();
      final status = jsonDecode(raw) as Map<String, dynamic>;
      final numVal = (status['status_num'] as num?)?.toInt() ?? -1;
      final stopped = await mainGetBoolOption(kOptionStopService);
      if (!mounted) return;
      if (numVal != _statusNum || stopped != _svcStopped) {
        setState(() {
          _statusNum = numVal;
          _svcStopped = stopped;
        });
      }
    } catch (e) {
      debugPrint('ader customer status failed: $e');
    }
  }

  Future<void> _copyId() async {
    final id = gFFI.serverModel.serverId.text.trim();
    if (id.isEmpty) return;
    await Clipboard.setData(ClipboardData(text: id));
    if (!mounted) return;
    setState(() => _copied = true);
    showToast(kAderToastCopied);
    _copiedTimer?.cancel();
    _copiedTimer = Timer(const Duration(seconds: 2), () {
      if (mounted) setState(() => _copied = false);
    });
  }

  Future<void> _refreshPassword() async {
    if (_refreshing) return;
    setState(() => _refreshing = true);
    try {
      await bind.mainUpdateTemporaryPassword();
    } catch (e) {
      debugPrint('ader customer password refresh failed: $e');
    }
    _refreshTimer?.cancel();
    _refreshTimer = Timer(const Duration(milliseconds: 900), () {
      if (mounted) setState(() => _refreshing = false);
    });
  }

  @override
  Widget build(BuildContext context) {
    final model = gFFI.serverModel;
    return Scaffold(
      backgroundColor: AderUiColors.bg,
      body: Container(
        decoration: const BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topCenter,
            end: Alignment.bottomCenter,
            colors: [Color(0xFFFFFFFF), AderUiColors.bg],
          ),
        ),
        child: Column(
          children: [
            const AderTopBar(),
            Expanded(
              child: Center(
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 560),
                  child: SingleChildScrollView(
                    padding: const EdgeInsets.fromLTRB(24, 10, 24, 16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        _buildBrandHeader(),
                        const SizedBox(height: 20),
                        _buildIdCard(model),
                        const SizedBox(height: 14),
                        _buildPasswordCard(model),
                        const SizedBox(height: 16),
                        Center(child: _buildStatusBadge()),
                        const SizedBox(height: 18),
                        Text(
                          kAderHelpLine,
                          textAlign: TextAlign.center,
                          style: const TextStyle(
                            fontSize: 15,
                            fontWeight: FontWeight.w600,
                            color: AderUiColors.ink,
                          ),
                        ),
                        const SizedBox(height: 12),
                        Center(child: _buildFooterLine()),
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildBrandHeader() {
    return Row(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        GestureDetector(
          behavior: HitTestBehavior.opaque,
          onTap: widget.onSecretLogoTap,
          child: const AderBrandMark(size: 46),
        ),
        const SizedBox(width: 14),
        Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              kAderBrandName,
              style: const TextStyle(
                fontSize: 26,
                fontWeight: FontWeight.w800,
                color: AderUiColors.ink,
                height: 1.1,
              ),
            ),
            const SizedBox(height: 3),
            Text(
              kAderTagline,
              style: const TextStyle(fontSize: 13, color: AderUiColors.sub),
            ),
          ],
        ),
      ],
    );
  }

  Widget _buildIdCard(ServerModel model) {
    return Container(
      padding: const EdgeInsets.fromLTRB(22, 16, 18, 18),
      decoration: aderCardDecoration(),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Row(
            children: [
              Icon(Icons.badge_outlined, size: 16, color: AderUiColors.sub),
              SizedBox(width: 6),
              Text(
                kAderIdLabel,
                style: TextStyle(
                  fontSize: 14,
                  fontWeight: FontWeight.w600,
                  color: AderUiColors.sub,
                ),
              ),
            ],
          ),
          const SizedBox(height: 4),
          ValueListenableBuilder<TextEditingValue>(
            valueListenable: model.serverId,
            builder: (context, value, _) {
              final text = value.text.isEmpty ? '—' : value.text;
              return Row(
                crossAxisAlignment: CrossAxisAlignment.center,
                children: [
                  Expanded(
                    child: FittedBox(
                      fit: BoxFit.scaleDown,
                      alignment: Alignment.centerLeft,
                      child: Text(
                        text,
                        maxLines: 1,
                        style: const TextStyle(
                          fontSize: 46,
                          fontWeight: FontWeight.w800,
                          color: AderUiColors.ink,
                          letterSpacing: 2,
                          fontFeatures: [FontFeature.tabularFigures()],
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(width: 12),
                  AderActionButton(
                    icon: _copied ? Icons.check_rounded : Icons.copy_rounded,
                    label: _copied ? kAderCopiedLabel : kAderCopyLabel,
                    filled: true,
                    onTap: _copyId,
                  ),
                ],
              );
            },
          ),
        ],
      ),
    );
  }

  Widget _buildPasswordCard(ServerModel model) {
    return Container(
      padding: const EdgeInsets.fromLTRB(22, 16, 18, 18),
      decoration: aderCardDecoration(),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Row(
            children: [
              Icon(Icons.key_rounded, size: 16, color: AderUiColors.sub),
              SizedBox(width: 6),
              Text(
                kAderPwLabel,
                style: TextStyle(
                  fontSize: 14,
                  fontWeight: FontWeight.w600,
                  color: AderUiColors.sub,
                ),
              ),
            ],
          ),
          const SizedBox(height: 4),
          ValueListenableBuilder<TextEditingValue>(
            valueListenable: model.serverPasswd,
            builder: (context, value, _) {
              final pass = value.text.isEmpty ? '—' : value.text;
              return Row(
                crossAxisAlignment: CrossAxisAlignment.center,
                children: [
                  Expanded(
                    child: FittedBox(
                      fit: BoxFit.scaleDown,
                      alignment: Alignment.centerLeft,
                      child: Text(
                        pass,
                        maxLines: 1,
                        style: const TextStyle(
                          fontSize: 42,
                          fontWeight: FontWeight.w800,
                          color: AderUiColors.primaryDark,
                          letterSpacing: 3,
                          fontFeatures: [FontFeature.tabularFigures()],
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(width: 12),
                  AderActionButton(
                    icon: Icons.refresh_rounded,
                    label: _refreshing ? kAderRefreshingLabel : kAderRefreshLabel,
                    filled: false,
                    onTap: _refreshPassword,
                  ),
                ],
              );
            },
          ),
        ],
      ),
    );
  }

  Widget _buildStatusBadge() {
    final Color color;
    final String label;
    if (_svcStopped) {
      color = AderUiColors.bad;
      label = '서비스가 중지되었습니다';
    } else if (_statusNum == 1) {
      color = AderUiColors.ok;
      label = '준비됨 · 원격 지원 대기 중';
    } else if (_statusNum == 0) {
      color = AderUiColors.warn;
      label = '연결 중...';
    } else {
      color = AderUiColors.bad;
      label = '서버에 연결할 수 없음';
    }
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(999),
        border: Border.all(color: AderUiColors.line),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Container(
            width: 9,
            height: 9,
            decoration: BoxDecoration(color: color, shape: BoxShape.circle),
          ),
          const SizedBox(width: 8),
          Text(
            label,
            style: TextStyle(
              fontSize: 14,
              fontWeight: FontWeight.w700,
              color: color,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildFooterLine() {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        InkWell(
          onTap: widget.onOpenSettings,
          borderRadius: BorderRadius.circular(6),
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 3),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: const [
                Icon(Icons.tune_rounded, size: 12, color: AderUiColors.sub),
                SizedBox(width: 3),
                Text(
                  kAderSettingsLabel,
                  style: TextStyle(fontSize: 11, color: AderUiColors.sub),
                ),
              ],
            ),
          ),
        ),
        const Text('·', style: TextStyle(fontSize: 11, color: AderUiColors.sub)),
        const SizedBox(width: 4),
        const Text(
          '© 에이더AI랩 · ',
          style: TextStyle(fontSize: 11, color: AderUiColors.sub),
        ),
        InkWell(
          onTap: _openLegal,
          child: const Text(
            kAderLegalText,
            style: TextStyle(
              fontSize: 11,
              color: AderUiColors.sub,
              decoration: TextDecoration.underline,
            ),
          ),
        ),
        const SizedBox(width: 6),
        FutureBuilder<String>(
          future: bind.mainGetVersion(),
          builder: (context, snapshot) {
            final version = snapshot.hasData ? 'v${snapshot.data}' : '';
            return Text(
              version,
              style: const TextStyle(fontSize: 11, color: AderUiColors.sub),
            );
          },
        ),
      ],
    );
  }

  Future<void> _openLegal() async {
    try {
      if (await canLaunchUrlString(kAderLegalUrl)) {
        await launchUrlString(kAderLegalUrl);
      }
    } catch (e) {
      debugPrint('ader customer legal url failed: $e');
    }
  }
}

// ---- 고객용 간소화 설정 (일반: 오디오 입력 장치 / 보안: 비밀번호+2FA / 정보) ---
class AderCustomerSettingsShell extends StatelessWidget {
  const AderCustomerSettingsShell({Key? key, required this.onBack}) : super(key: key);
  final VoidCallback onBack;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AderUiColors.bg,
      body: Column(
        children: [
          AderTopBar(
            leading: InkWell(
              onTap: onBack,
              borderRadius: BorderRadius.circular(8),
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: const [
                    Icon(Icons.arrow_back_rounded,
                        size: 18, color: AderUiColors.ink),
                    SizedBox(width: 4),
                    Text(
                      kAderBackLabel,
                      style: TextStyle(
                        fontSize: 13,
                        fontWeight: FontWeight.w700,
                        color: AderUiColors.ink,
                      ),
                    ),
                  ],
                ),
              ),
            ),
            center: Text(
              kAderSettingsLabel,
              style: const TextStyle(
                fontSize: 13,
                fontWeight: FontWeight.w700,
                color: AderUiColors.sub,
              ),
            ),
          ),
          Expanded(
            child: DesktopSettingPage(initialTabkey: SettingsTabKey.general),
          ),
        ],
      ),
    );
  }
}

// ---- 정보(About) 탭 고객용 카드 — desktop_setting_page.dart 의 _About 이 반환 ---
class AderCustomerAboutCard extends StatelessWidget {
  const AderCustomerAboutCard({Key? key}) : super(key: key);

  Future<void> _openLegal() async {
    try {
      if (await canLaunchUrlString(kAderLegalUrl)) {
        await launchUrlString(kAderLegalUrl);
      }
    } catch (e) {
      debugPrint('ader customer legal url failed: $e');
    }
  }

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<String>(
      future: bind.mainGetVersion(),
      builder: (context, snapshot) {
        final version = snapshot.hasData ? snapshot.data! : '';
        return SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 520),
              child: Container(
                padding: const EdgeInsets.all(24),
                decoration: aderCardDecoration(),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Row(
                      children: [
                        const AderBrandMark(size: 36),
                        const SizedBox(width: 12),
                        Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Text(
                              kAderBrandName,
                              style: const TextStyle(
                                fontSize: 20,
                                fontWeight: FontWeight.w800,
                                color: AderUiColors.ink,
                              ),
                            ),
                            const SizedBox(height: 2),
                            Text(
                              kAderTagline,
                              style: const TextStyle(
                                fontSize: 12,
                                color: AderUiColors.sub,
                              ),
                            ),
                          ],
                        ),
                      ],
                    ),
                    const SizedBox(height: 16),
                    Text(
                      '$kAderVersionLabel  $version',
                      style: const TextStyle(
                        fontSize: 14,
                        fontWeight: FontWeight.w600,
                        color: AderUiColors.ink,
                      ),
                    ),
                    const SizedBox(height: 14),
                    const Divider(height: 1, color: AderUiColors.line),
                    const SizedBox(height: 12),
                    InkWell(
                      onTap: _openLegal,
                      child: const Text(
                        kAderLegalText,
                        style: TextStyle(
                          fontSize: 12,
                          color: AderUiColors.sub,
                          decoration: TextDecoration.underline,
                        ),
                      ),
                    ),
                    const SizedBox(height: 4),
                    const Text(
                      '© 에이더AI랩 · AGPL-3.0',
                      style: TextStyle(fontSize: 11, color: AderUiColors.sub),
                    ),
                  ],
                ),
              ),
            ),
          ),
        );
      },
    );
  }
}

// ---- 공용 위젯 ---------------------------------------------------------------
class AderBrandMark extends StatelessWidget {
  const AderBrandMark({Key? key, this.size = 40, this.shadow = true}) : super(key: key);
  final double size;
  final bool shadow;

  @override
  Widget build(BuildContext context) {
    final box = Container(
      width: size,
      height: size,
      decoration: BoxDecoration(
        color: AderUiColors.primary,
        borderRadius: BorderRadius.circular(size * 0.28),
        boxShadow: shadow
            ? [
                BoxShadow(
                  color: AderUiColors.primary.withOpacity(0.25),
                  blurRadius: 10,
                  offset: const Offset(0, 3),
                ),
              ]
            : null,
      ),
      child: Icon(
        Icons.desktop_windows_rounded,
        color: Colors.white,
        size: size * 0.58,
      ),
    );
    // apply-simple-ui.py 가 교체한 assets/icon.png (에이더 원격 심볼) 우선 사용,
    // 없으면 위 그린 심볼로 대체.
    return ClipRRect(
      borderRadius: BorderRadius.circular(size * 0.28),
      child: Image.asset(
        'assets/icon.png',
        width: size,
        height: size,
        fit: BoxFit.contain,
        errorBuilder: (ctx, error, stackTrace) => box,
      ),
    );
  }
}

class AderTopBar extends StatelessWidget {
  const AderTopBar({Key? key, this.leading, this.center}) : super(key: key);
  final Widget? leading;
  final Widget? center;

  @override
  Widget build(BuildContext context) {
    return Container(
      height: 40,
      decoration: const BoxDecoration(
        color: Colors.white,
        border: Border(bottom: BorderSide(color: AderUiColors.line)),
      ),
      child: Row(
        children: [
          if (leading != null) leading!,
          Expanded(
            child: GestureDetector(
              behavior: HitTestBehavior.opaque,
              onPanStart: (_) {
                if (isDesktop) windowManager.startDragging();
              },
              child: center != null
                  ? Center(child: center)
                  : Row(
                      children: [
                        const SizedBox(width: 12),
                        const AderBrandMark(size: 20, shadow: false),
                        const SizedBox(width: 8),
                        Text(
                          kAderBrandName,
                          style: const TextStyle(
                            fontSize: 13,
                            fontWeight: FontWeight.w700,
                            color: AderUiColors.ink,
                          ),
                        ),
                      ],
                    ),
            ),
          ),
          AderTopBarButton(
            icon: Icons.minimize_rounded,
            tooltip: '최소화',
            onTap: () {
              if (isDesktop) windowManager.minimize();
            },
          ),
          AderTopBarButton(
            icon: Icons.close_rounded,
            tooltip: '닫기',
            onTap: () {
              if (isDesktop) windowManager.close();
            },
          ),
          const SizedBox(width: 4),
        ],
      ),
    );
  }
}

class AderTopBarButton extends StatelessWidget {
  const AderTopBarButton({
    Key? key,
    required this.icon,
    required this.tooltip,
    required this.onTap,
  }) : super(key: key);

  final IconData icon;
  final String tooltip;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Tooltip(
      message: tooltip,
      child: InkWell(
        onTap: onTap,
        child: SizedBox(
          width: 40,
          height: 40,
          child: Icon(icon, size: 18, color: AderUiColors.sub),
        ),
      ),
    );
  }
}

class AderActionButton extends StatelessWidget {
  const AderActionButton({
    Key? key,
    required this.icon,
    required this.label,
    required this.filled,
    required this.onTap,
  }) : super(key: key);

  final IconData icon;
  final String label;
  final bool filled;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final bg = filled ? AderUiColors.primary : Colors.white;
    final fg = filled ? Colors.white : AderUiColors.primaryDark;
    return Material(
      color: bg,
      borderRadius: BorderRadius.circular(12),
      child: InkWell(
        borderRadius: BorderRadius.circular(12),
        onTap: onTap,
        child: Container(
          height: 46,
          padding: const EdgeInsets.symmetric(horizontal: 16),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(12),
            border: Border.all(
              color: filled
                  ? AderUiColors.primary
                  : AderUiColors.primary.withOpacity(0.45),
            ),
          ),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(icon, size: 18, color: fg),
              const SizedBox(width: 6),
              Text(
                label,
                style: TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.w700,
                  color: fg,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

BoxDecoration aderCardDecoration() {
  return BoxDecoration(
    color: Colors.white,
    borderRadius: BorderRadius.circular(18),
    border: Border.all(color: AderUiColors.line),
    boxShadow: const [
      BoxShadow(
        color: Color(0x0F0F172A),
        blurRadius: 18,
        offset: Offset(0, 6),
      ),
    ],
  );
}
