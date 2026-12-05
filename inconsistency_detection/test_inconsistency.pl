:- encoding(utf8).
:- multifile risque/4, seuil/2, attr/3.
:- dynamic seuil/2, attr/3.

% =====================================================================
%  test_inconsistency.pl - commandes inventées pour tester la famille
%  incoherence SANS Python.
%
%  Dans swipl, à la racine du dépôt (adapter le dossier si besoin) :
%    ?- consult('inconsistency_detection/inconsistency_rules.pl').
%    ?- consult('inconsistency_detection/test_inconsistency.pl').
%    ?- incoherence_tester.
% =====================================================================

% t_normal : tout correspond                         -> attendu 0 (pas de risque)
attr(t_normal, pays_facturation, maroc).
attr(t_normal, pays_livraison, maroc).
attr(t_normal, pays_ip, maroc).
attr(t_normal, pays_carte, maroc).
attr(t_normal, nom_compte, 'Rim Alaoui').
attr(t_normal, nom_carte, 'Rim Alaoui').
attr(t_normal, email, 'rim.alaoui@gmail.com').
attr(t_normal, date_creation_compte, '2024-01-10').
attr(t_normal, date_commande, '2026-11-20 10:15').

% t_cadeau : seulement la livraison est différente     -> attendu 15
attr(t_cadeau, pays_facturation, maroc).
attr(t_cadeau, pays_livraison, belgique).
attr(t_cadeau, pays_ip, maroc).
attr(t_cadeau, pays_carte, maroc).
attr(t_cadeau, nom_compte, 'Salma El Fassi').
attr(t_cadeau, nom_carte, 'Salma El Fassi').
attr(t_cadeau, email, 'salma.elfassi@hotmail.com').
attr(t_cadeau, date_creation_compte, '2023-02-11').
attr(t_cadeau, date_commande, '2026-11-01 16:48').

% t_deux_pays : livraison + IP différents              -> attendu 50
attr(t_deux_pays, pays_facturation, maroc).
attr(t_deux_pays, pays_livraison, espagne).
attr(t_deux_pays, pays_ip, espagne).
attr(t_deux_pays, pays_carte, maroc).
attr(t_deux_pays, nom_compte, 'Houda Chraibi').
attr(t_deux_pays, nom_carte, 'Houda Chraibi').
attr(t_deux_pays, email, 'houda.chraibi@outlook.com').
attr(t_deux_pays, date_creation_compte, '2023-05-07').
attr(t_deux_pays, date_commande, '2026-11-10 18:50').

% t_tout : tout est suspect (130 avant plafond)        -> attendu 50 (plafond)
attr(t_tout, pays_facturation, maroc).
attr(t_tout, pays_livraison, nigeria).
attr(t_tout, pays_ip, 'pays-bas').
attr(t_tout, pays_carte, france).
attr(t_tout, nom_compte, 'Karim Alaoui').
attr(t_tout, nom_carte, 'Martin Dupont').
attr(t_tout, email, 'xk92jd8@tempmail.com').
attr(t_tout, date_creation_compte, '2026-11-20').
attr(t_tout, date_commande, '2026-11-20 23:47').

% t_secondes : dates en secondes, compte de 1 jour     -> attendu 10
% (2026-11-20 00:00 et 2026-11-21 15:27, en secondes UTC)
attr(t_secondes, pays_facturation, maroc).
attr(t_secondes, pays_livraison, maroc).
attr(t_secondes, pays_ip, maroc).
attr(t_secondes, pays_carte, maroc).
attr(t_secondes, nom_compte, 'Nabil Tazi').
attr(t_secondes, nom_carte, 'Nabil Tazi').
attr(t_secondes, email, 'nabil.tazi@gmail.com').
attr(t_secondes, date_creation_compte, 1795132800).
attr(t_secondes, date_commande, 1795274820).

% Affiche les points de chaque commande de test et compare
incoherence_tester :-
    forall(member(Id-Attendu,
                  [t_normal-0, t_cadeau-15, t_deux_pays-50, t_tout-50, t_secondes-10]),
           ( (   risque(Id, incoherence, Points, Raison)
             ->  true
             ;   Points = 0, Raison = "aucun signal"
             ),
             ( Points =:= Attendu -> Ok = 'OK' ; Ok = 'ERREUR' ),
             format("~w : ~w points (attendu ~w) ~w~n   ~s~n",
                    [Id, Points, Attendu, Ok, Raison]) )).
