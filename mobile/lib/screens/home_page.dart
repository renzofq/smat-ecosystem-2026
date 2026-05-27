import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'dart:async';
import '../services/auth_service.dart';
import '../services/api_service.dart';
import 'login_screen.dart';

class HomePage extends StatefulWidget {
  const HomePage({super.key});

  @override
  State<HomePage> createState() => _HomePageState();
}

class _HomePageState extends State<HomePage> {
  // Ahora manejamos un Future con la lista de lecturas en bruto de la DB
  late Future<List<Map<String, dynamic>>> futureLecturas;
  Timer? _refreshTimer;

  final ApiService apiService = ApiService(); 
  final AuthService authService = AuthService(); 

  @override
  void initState() {
    super.initState();
    _cargarDatos();
    
    // Configura el refresco automático de la pantalla cada 5 segundos
    _refreshTimer = Timer.periodic(const Duration(seconds: 5), (timer) {
      _cargarDatos();
    });
  }

  @override
  void dispose() {
    // Es muy importante cancelar el Timer cuando salimos de la app para no agotar la RAM
    _refreshTimer?.cancel();
    super.dispose();
  }

  void _cargarDatos() {
    if (!mounted) return;
    setState(() {
      // Reutilizamos el baseUrl de tu apiService haciendo una consulta directa a /lecturas
      futureLecturas = _obtenerHistorialLecturas();
    });
  }

  // Función puente para traer las lecturas de forma ordenada (las más nuevas primero)
  Future<List<Map<String, dynamic>>> _obtenerHistorialLecturas() async {
    try {
      final response = await http.get(
        Uri.parse('${apiService.baseUrl}/lecturas'),
      ).timeout(const Duration(seconds: 5));

      if (response.statusCode == 200) {
        List jsonResponse = json.decode(utf8.decode(response.bodyBytes));
        // Mapeamos los datos a una lista manipulable
        List<Map<String, dynamic>> lecturas = List<Map<String, dynamic>>.from(jsonResponse);
        
        // OPCIONAL: Las invertimos para que la lectura de la ráfaga más reciente salga arriba de todo
        return lecturas.reversed.toList();
      } else {
        throw Exception('Código de error del servidor: ${response.statusCode}');
      }
    } catch (e) {
      throw Exception('Sin comunicación con el servidor IoT: $e');
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Telemetría en Vivo SMAT'),
        backgroundColor: Colors.teal,
        foregroundColor: Colors.white,
        actions: [
          IconButton(
            icon: const Icon(Icons.logout),
            onPressed: () async {
              _refreshTimer?.cancel(); // Frena las peticiones antes de desloguear
              await authService.logout();
              if (!mounted) return;
              Navigator.pushAndRemoveUntil(
                context,
                MaterialPageRoute(builder: (context) => const LoginScreen()),
                (route) => false,
              );
            },
          )
        ],
      ),
      body: FutureBuilder<List<Map<String, dynamic>>>(
        future: futureLecturas,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting && !snapshot.hasData) {
            return const Center(child: CircularProgressIndicator());
          } else if (snapshot.hasError) {
            return Center(
              child: Padding(
                padding: const EdgeInsets.all(20.0),
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    const Icon(Icons.cloud_off, size: 60, color: Colors.grey),
                    const SizedBox(height: 10),
                    Text(
                      '${snapshot.error}',
                      textAlign: TextAlign.center,
                      style: const TextStyle(color: Colors.grey),
                    ),
                    const SizedBox(height: 15),
                    ElevatedButton(
                      onPressed: _cargarDatos,
                      child: const Text('Reintentar Conexión'),
                    )
                  ],
                ),
              ),
            );
          } else if (!snapshot.hasData || snapshot.data!.isEmpty) {
            return RefreshIndicator(
              onRefresh: () async => _cargarDatos(),
              child: SingleChildScrollView(
                physics: const AlwaysScrollableScrollPhysics(),
                child: Container(
                  height: MediaQuery.of(context).size.height * 0.7,
                  alignment: Alignment.center,
                  child: const Text(
                    'Esperando primeras ráfagas del sensor...',
                    style: TextStyle(fontSize: 16, color: Colors.grey),
                  ),
                ),
              ),
            );
          }

          final listaLecturas = snapshot.data!;

          return RefreshIndicator(
            onRefresh: () async => _cargarDatos(),
            child: ListView.builder(
              physics: const AlwaysScrollableScrollPhysics(),
              itemCount: listaLecturas.length,
              itemBuilder: (context, index) {
                final lectura = listaLecturas[index];
                final double valorActual = (lectura['valor'] as num).toDouble();
                
                // VALIDACIÓN EN APP: El umbral crítico de inundación es > 70.0 cm
                final bool esCritico = valorActual > 70.0; 

                return Card(
                  margin: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                  elevation: esCritico ? 4 : 2,
                  // MODIFICACIÓN DINÁMICA DE INTERFAZ: Cambia el fondo a rojo suave si está en peligro
                  color: esCritico ? Colors.red.shade100 : Colors.white,
                  child: ListTile(
                    leading: CircleAvatar(
                      backgroundColor: esCritico ? Colors.red : Colors.teal.shade50,
                      child: Icon(
                        esCritico ? Icons.warning_amber_rounded : Icons.water_drop,
                        color: esCritico ? Colors.white : Colors.teal,
                      ),
                    ),
                    title: Text(
                      "Lectura #${lectura['id']}",
                      style: TextStyle(
                        fontWeight: FontWeight.bold,
                        color: esCritico ? Colors.red.shade900 : Colors.black,
                      ),
                    ),
                    subtitle: Padding(
                      padding: const EdgeInsets.only(top: 4.0),

                      child: Text(
                        "Nivel del Río: $valorActual cm\nEstación de Origen ID: ${lectura['estacion_id']}",
                        style: TextStyle(
                        fontSize: 14,
                        color: esCritico ? Colors.red.shade800 : Colors.black54,
                      ),
                      ),
                    ),
                    isThreeLine: true,
                    trailing: esCritico
                        ? const Chip(
                            label: Text(
                              "🚨 CRÍTICO",
                              style: TextStyle(
                                color: Colors.white, 
                                fontWeight: FontWeight.bold,
                                fontSize: 11
                              ),
                            ),
                            backgroundColor: Colors.red,
                          )
                        : Text(
                            "Normal",
                            style: TextStyle(color: Colors.green.shade700, fontWeight: FontWeight.w500),
                          ),
                  ),
                );
              },
            ),
          );
        },
      ),
    );
  }
}