// EN TU models/estacion.dart
class Estacion {
  final int id;
  final String nombre;
  final String ubicacion;
  final double? ultimaLectura; // <-- Guardaremos aquí el valor más reciente

  Estacion({
    required this.id,
    required this.nombre,
    required this.ubicacion,
    this.ultimaLectura,
  });

  factory Estacion.fromJson(Map<String, dynamic> json) {
    // Mapeamos las lecturas si es que vienen en el JSON
    double? valorReciente;
    if (json['lecturas'] != null && (json['lecturas'] as List).isNotEmpty) {
      // Tomamos la última lectura de la lista (la más nueva)
      valorReciente = (json['lecturas'].last['valor'] as num).toDouble();
    }

    return Estacion(
      id: json['id'],
      nombre: json['nombre'],
      ubicacion: json['ubicacion'],
      ultimaLectura: valorReciente, // <-- Mapeado con éxito
    );
  }
}