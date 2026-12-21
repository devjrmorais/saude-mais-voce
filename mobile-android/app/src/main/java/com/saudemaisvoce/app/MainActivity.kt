package com.saudemaisvoce.app

import android.annotation.SuppressLint
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Bundle
import android.webkit.PermissionRequest
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient

class MainActivity : Activity() {
    private lateinit var webView: WebView
    private var callWebView: WebView? = null
    private var uploadCallback: ValueCallback<Array<Uri>>? = null
    private var pendingMediaRequest: PermissionRequest? = null

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        webView = WebView(this).apply {
            settings.javaScriptEnabled = true
            settings.javaScriptCanOpenWindowsAutomatically = true
            settings.setSupportMultipleWindows(true)
            settings.domStorageEnabled = true
            settings.allowFileAccess = false
            settings.allowContentAccess = true
            settings.mediaPlaybackRequiresUserGesture = false
            webViewClient = object : WebViewClient() {
                override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                    val uri = request.url
                    if (uri.scheme == "https" && uri.host == "8x8.vc") {
                        return abrirNoNavegador(uri)
                    }
                    return uri.scheme != "https" && uri.scheme != "http"
                }
            }
            webChromeClient = object : WebChromeClient() {
                override fun onPermissionRequest(request: PermissionRequest) {
                    runOnUiThread {
                        val trustedOrigin = request.origin.host?.let {
                            it == "8x8.vc" || it.endsWith(".8x8.vc") || it == "jitsi.net" || it.endsWith(".jitsi.net")
                        } == true
                        if (!trustedOrigin) {
                            request.deny()
                            return@runOnUiThread
                        }

                        val requested = request.resources.filter {
                            it == PermissionRequest.RESOURCE_VIDEO_CAPTURE ||
                                it == PermissionRequest.RESOURCE_AUDIO_CAPTURE
                        }
                        if (requested.isEmpty()) {
                            request.deny()
                            return@runOnUiThread
                        }

                        val needsCamera = requested.contains(PermissionRequest.RESOURCE_VIDEO_CAPTURE) &&
                            checkSelfPermission(android.Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED
                        val needsMicrophone = requested.contains(PermissionRequest.RESOURCE_AUDIO_CAPTURE) &&
                            checkSelfPermission(android.Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED
                        if (needsCamera || needsMicrophone) {
                            pendingMediaRequest = request
                            val permissions = buildList {
                                if (needsCamera) add(android.Manifest.permission.CAMERA)
                                if (needsMicrophone) add(android.Manifest.permission.RECORD_AUDIO)
                            }.toTypedArray()
                            requestPermissions(permissions, MEDIA_PERMISSION_REQUEST)
                        } else {
                            request.grant(requested.toTypedArray())
                        }
                    }
                }

                override fun onCreateWindow(
                    view: WebView,
                    isDialog: Boolean,
                    isUserGesture: Boolean,
                    resultMsg: android.os.Message
                ): Boolean {
                    val popup = WebView(this@MainActivity)
                    popup.settings.javaScriptEnabled = true
                    popup.settings.domStorageEnabled = true
                    popup.settings.mediaPlaybackRequiresUserGesture = false
                    popup.webViewClient = object : WebViewClient() {
                        override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                            val uri = request.url
                            if (uri.scheme == "https" && uri.host == "8x8.vc") {
                                if (abrirNoNavegador(uri)) {
                                    view.destroy()
                                    callWebView = null
                                    setContentView(webView)
                                    return true
                                }
                            }
                            return uri.scheme != "https" && uri.scheme != "http"
                        }
                    }
                    popup.webChromeClient = this
                    callWebView?.destroy()
                    callWebView = popup
                    val transport = resultMsg.obj as WebView.WebViewTransport
                    transport.webView = popup
                    resultMsg.sendToTarget()
                    setContentView(popup)
                    return true
                }

                override fun onCloseWindow(window: WebView) {
                    if (window == callWebView) {
                        callWebView?.destroy()
                        callWebView = null
                        setContentView(webView)
                    }
                }

                override fun onShowFileChooser(
                    view: WebView,
                    filePathCallback: ValueCallback<Array<Uri>>,
                    fileChooserParams: FileChooserParams
                ): Boolean {
                    uploadCallback?.onReceiveValue(null)
                    uploadCallback = filePathCallback
                    return try {
                        startActivityForResult(fileChooserParams.createIntent(), FILE_PICKER_REQUEST)
                        true
                    } catch (_: Exception) {
                        uploadCallback = null
                        false
                    }
                }
            }
        }
        setContentView(webView)

        if (savedInstanceState == null) {
            webView.loadUrl(BuildConfig.APP_WEB_URL)
        } else {
            webView.restoreState(savedInstanceState)
        }
    }

    override fun onRequestPermissionsResult(
        requestCode: Int,
        permissions: Array<out String>,
        grantResults: IntArray
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode != MEDIA_PERMISSION_REQUEST) return

        val request = pendingMediaRequest ?: return
        pendingMediaRequest = null
        val granted = permissions.indices
            .filter { grantResults.getOrNull(it) == PackageManager.PERMISSION_GRANTED }
            .mapNotNull { permissions.getOrNull(it) }
        val resources = buildList {
            if (android.Manifest.permission.CAMERA in granted &&
                PermissionRequest.RESOURCE_VIDEO_CAPTURE in request.resources
            ) add(PermissionRequest.RESOURCE_VIDEO_CAPTURE)
            if (android.Manifest.permission.RECORD_AUDIO in granted &&
                PermissionRequest.RESOURCE_AUDIO_CAPTURE in request.resources
            ) add(PermissionRequest.RESOURCE_AUDIO_CAPTURE)
        }
        if (resources.isEmpty()) request.deny() else request.grant(resources.toTypedArray())
    }

    @Deprecated("WebView file picker callback")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == FILE_PICKER_REQUEST) {
            uploadCallback?.onReceiveValue(
                if (resultCode == RESULT_OK) WebChromeClient.FileChooserParams.parseResult(resultCode, data) else null
            )
            uploadCallback = null
        }
    }

    override fun onSaveInstanceState(outState: Bundle) {
        webView.saveState(outState)
        super.onSaveInstanceState(outState)
    }

    @Deprecated("Android back navigation")
    override fun onBackPressed() {
        if (::webView.isInitialized && webView.canGoBack()) webView.goBack() else super.onBackPressed()
    }

    override fun onDestroy() {
        uploadCallback?.onReceiveValue(null)
        callWebView?.destroy()
        webView.destroy()
        super.onDestroy()
    }

    private companion object {
        const val FILE_PICKER_REQUEST = 4107
        const val MEDIA_PERMISSION_REQUEST = 4108
    }

    private fun abrirNoNavegador(uri: Uri): Boolean {
        return try {
            startActivity(Intent(Intent.ACTION_VIEW, uri))
            true
        } catch (_: Exception) {
            false
        }
    }
}
