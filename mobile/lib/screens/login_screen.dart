import 'package:flutter/material.dart';
import '../services/auth_service.dart';
import 'home_page.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _userController = TextEditingController();
  final _passController = TextEditingController();
  
  // 1. Instancia única del servicio para optimizar recursos
  final _authService = AuthService(); 
  bool _isLoading = false;

  // 2. Liberamos la memoria de los controladores al destruir la vista
  @override
  void dispose() {
    _userController.dispose();
    _passController.dispose();
    super.dispose();
  }

  void _handleLogin() async {
    // Validar que los campos no estén vacíos antes de gastar recursos de red
    if (_userController.text.trim().isEmpty || _passController.text.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Por favor, llena todos los campos')),
      );
      return;
    }

    setState(() => _isLoading = true);

    bool success = await _authService.login(
      _userController.text.trim(), // Usamos .trim() para quitar espacios accidentales al inicio/final
      _passController.text
    );

    // 3. PROTECCIÓN CRÍTICA: Si el usuario salió de la pantalla durante la espera, frena la ejecución
    if (!mounted) return;

    setState(() => _isLoading = false);

    if (success) {
      Navigator.pushReplacement(
        context,
        MaterialPageRoute(builder: (context) => const HomePage())
      );
    } else {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Credenciales incorrectas o servidor offline')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Ingreso al SMAT')),
      body: Padding(
        padding: const EdgeInsets.all(20.0),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            TextField(
              controller: _userController, 
              decoration: const InputDecoration(labelText: 'Usuario')
            ),
            TextField(
              controller: _passController, 
              decoration: const InputDecoration(labelText: 'Contraseña'), 
              obscureText: true
            ),
            const SizedBox(height: 30),
            _isLoading
                ? const CircularProgressIndicator()
                : ElevatedButton(
                    onPressed: _handleLogin, 
                    child: const Text('Iniciar Sesión')
                  )
          ],
        ),
      ),
    );
  }
}